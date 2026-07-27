import time
import re
from concurrent.futures import ThreadPoolExecutor
import mss
import numpy as np
import cv2
import pytesseract
from deep_translator import GoogleTranslator

from .config import log

class ParagraphTranslator:
    """Переводит абзацы текста через Google Translate — все абзацы одного
    запроса параллельно (по одному потоку на абзац)."""

    def __init__(self, target_language='ru', max_workers=8):
        self._target_language = target_language
        self._max_workers = max_workers

    def _translate_one(self, paragraph):
        try:
            translator = GoogleTranslator(source='auto', target=self._target_language)
            return translator.translate(paragraph).strip()
        except Exception as e:
            log.warning(f"Ошибка перевода абзаца: {e}")
            return ""

    def translate_batch(self, paragraphs):
        workers = min(self._max_workers, len(paragraphs))
        with ThreadPoolExecutor(max_workers=workers) as executor:
            return list(executor.map(self._translate_one, paragraphs))

class ScreenOcrTranslator:
    """Пайплайн одного перевода: скриншот region -> предобработка ->
    OCR -> определение и фиксация языка -> очистка текста -> разбивка на
    абзацы -> перевод -> сигнал в UI. Каждый шаг — отдельный метод, вместо
    одной функции на весь процесс."""

    TESS_CONFIG = r'--oem 3 --psm 6 -c load_system_dawg=0 -c load_freq_dawg=0 -c load_punc_dawg=0 -c load_number_dawg=0'
    TESS_CONFIG_FALLBACK = r'--oem 3 --psm 11 -c load_system_dawg=0 -c load_freq_dawg=0 -c load_punc_dawg=0 -c load_number_dawg=0'
    VALID_SHORT_WORDS = {'а', 'и', 'в', 'с', 'у', 'о', 'я', 'к', 'б', 'ж', 'н', 'м', 'т',
                         'a', 'i', 'o', 'u', 'y', 'e', 'd', 'la', 'el', 'en', 'un'}

    def __init__(self, signals, language_manager, translator):
        self._signals = signals
        self._language_manager = language_manager
        self._translator = translator

    def translate_region(self, rect):
        self._signals.status_update.emit("Обработка...")
        t_total_start = time.time()

        t0 = time.time()
        prepared_img = self._capture_and_preprocess(rect)
        t_capture = time.time() - t0

        t0 = time.time()
        text, is_first_pass, ocr_langs = self._run_ocr(prepared_img)
        t_ocr = time.time() - t0
        log.info(
            f"[ВРЕМЯ] Скриншот занял {t_capture:.2f} сек, OCR занял {t_ocr:.2f} сек "
            f"({'полный перебор языков' if is_first_pass else 'зафиксированный язык: ' + ocr_langs})"
        )

        if is_first_pass and len(text.split()) >= 3:
            self._language_manager.detect_and_lock(text)

        paragraphs = self._split_into_paragraphs(self._clean_text(text))

        if not paragraphs or (len(paragraphs) == 1 and len(paragraphs[0]) < 2):
            self._signals.text_ready.emit("<span style='color: #ff6b6b;'>Текст на экране не обнаружен.</span>")
            self._signals.notify.emit("Текст не найден", "На выделенном участке экрана не удалось распознать текст.")
            return

        log.info(f"--- ОБНАРУЖЕННЫЕ АБЗАЦЫ ОРИГИНАЛА ({len(paragraphs)} шт.) ---")
        for idx, paragraph in enumerate(paragraphs):
            log.info(f"Абзац {idx+1}: {paragraph}")

        self._signals.status_update.emit("Перевод...")
        t_translate_start = time.time()
        translated = self._translator.translate_batch(paragraphs)
        log.info(f"[ВРЕМЯ] Перевод занял {time.time() - t_translate_start:.2f} сек")

        html = self._build_html(translated)
        if not html:
            self._signals.text_ready.emit("<span style='color: #ff6b6b;'>Сервер перевода не ответил.</span>")
            self._signals.notify.emit("Ошибка перевода", "Сервер перевода не ответил. Проверьте подключение к интернету.")
        else:
            self._signals.text_ready.emit(html)

        log.info(f"[ВРЕМЯ] ИТОГО: {time.time() - t_total_start:.2f} сек")

    def _capture_and_preprocess(self, rect):
        """Скриншот региона экрана и подготовка изображения для OCR."""
        with mss.MSS() as sct:
            screenshot = sct.grab(rect)
        img = np.array(screenshot)
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        gray = cv2.cvtColor(img_rgb, cv2.COLOR_BGR2GRAY)

        # Инверсия светлого текста на тёмном фоне (стандарт для игровых
        # интерфейсов и тёмных тем) — Tesseract надёжнее распознаёт чёрный
        # текст на светлом фоне.
        if np.mean(gray) < 127:
            gray = cv2.bitwise_not(gray)

        # Увеличение в 2 раза сглаживает пиксели шрифта и повышает точность
        # распознавания; больший коэффициент масштабирования ощутимо
        # замедляет OCR (объём изображения растёт квадратично), не давая
        # заметного прироста качества.
        gray_large = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)

        # Размытие по Гауссу убирает шумы субпикселей и лечит "рваные" края букв.
        gray_large = cv2.fastNlMeansDenoising(gray_large, None, 10, 7, 21)

        # Чёткое разделение на чёрный текст и белый фон без промежуточных полутонов.
        return cv2.adaptiveThreshold(gray_large, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10)

    def _run_ocr(self, prepared_img):
        """Возвращает (распознанный_текст, is_first_pass, использованные_языки)."""
        ocr_langs, is_first_pass = self._language_manager.ocr_languages_for(prepared_img)

        try:
            text = pytesseract.image_to_string(prepared_img, lang=ocr_langs, config=self.TESS_CONFIG).strip()
            if len(text.split()) < 10:
                text = pytesseract.image_to_string(prepared_img, lang=ocr_langs, config=self.TESS_CONFIG_FALLBACK).strip()
        except Exception:
            text = pytesseract.image_to_string(prepared_img, lang='eng', config=self.TESS_CONFIG).strip()

        return text, is_first_pass, ocr_langs

    def _clean_text(self, text):
        """Убирает типичный мусор OCR: разорванные апострофы, служебные
        символы, огрызки нераспознанных иконок/эмодзи в конце текста."""
        # Апострофы склеиваем первыми, пока они на месте — Tesseract иногда
        # распознаёт их с пробелами вокруг ("doesn ' t" вместо "doesn't").
        # После удаления служебных символов ниже апостроф уже станет
        # пробелом, и склеивать будет нечего — окончание "t"/"s" потеряется.
        text = re.sub(r"(\w)\s*['’]\s*(t|s|re|ve|ll|d|m)\b", r"\1'\2", text, flags=re.IGNORECASE)
        text = re.sub(r'[{}\[\]()_|\\/<>@#$^*~`’+=]', ' ', text)
        text = re.sub(r'\s+[оoОO0]\??\s*(?=[.,!?\n]|$)', ' ', text)
        text = re.sub(r'\s+[СсСCOОo0]{1,2}\s*$', '', text)
        # Иконки/смайлики, которые Tesseract не может распознать как
        # картинку, он иногда подменяет короткими "огрызками" текста —
        # почти всегда отдельным коротким фрагментом в самом конце, после
        # финальной точки/знака препинания.
        text = re.sub(r'(?<=[.!?…”"\'])\s*\b[A-ZА-ЯЁ]{1,3}\b\s*$', '', text)
        return text

    def _split_into_paragraphs(self, text):
        """Восстанавливает абзацы из плоского списка строк, которые
        возвращает Tesseract, — по длине строки относительно самой длинной
        на экране, завершающей пунктуации и признакам начала реплики
        диалога (тире, кавычки)."""
        lines = []
        for raw_line in text.split('\n'):
            line = raw_line.strip()
            if not line:
                lines.append("")
                continue
            words = [w for w in line.split() if not (len(w) == 1 and w.lower() not in self.VALID_SHORT_WORDS)]
            clean_line = " ".join(words).strip()
            if clean_line:
                lines.append(clean_line)

        max_len = max((len(l) for l in lines if l), default=0)

        paragraphs = []
        current = []
        for i, line in enumerate(lines):
            if not line:
                if current:
                    paragraphs.append(" ".join(current))
                    current = []
                continue

            current.append(line)
            is_short_line = len(line) < (max_len * 0.82)
            ends_with_punct = line.endswith(('.', '!', '?', '"', '”', '…'))
            next_is_dialogue = (
                i + 1 < len(lines) and lines[i + 1]
                and lines[i + 1].startswith(('“', '"', '—', '-', '«'))
            )

            if (is_short_line and ends_with_punct) or next_is_dialogue:
                paragraphs.append(" ".join(current))
                current = []

        if current:
            paragraphs.append(" ".join(current))

        return [p.strip() for p in paragraphs if p.strip()]

    @staticmethod
    def _build_html(translated_paragraphs):
        html = ""
        for index, paragraph in enumerate(p for p in translated_paragraphs if p):
            margin_top = "0px" if index == 0 else "16px"
            html += f"<p style='margin-top: {margin_top}; margin-bottom: 16px; text-indent: 24px; line-height: 1.45;'>{paragraph}</p>"
        return html
