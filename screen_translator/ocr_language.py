import os
import re
import pytesseract
from langdetect import DetectorFactory, detect_langs

from .config import log

DetectorFactory.seed = 0  # стабильные (не случайные) результаты определения языка

class OcrLanguageManager:
    """Определяет и фиксирует язык распознаваемого текста для Tesseract OCR.

    Инкапсулирует состояние, которое иначе пришлось бы держать в модульных
    глобальных переменных: текущий зафиксированный язык и кэш языков,
    установленных в tessdata. Первый перевод в сессии (или после reset())
    ищет язык среди всех кандидатов; как только он определён с достаточной
    уверенностью, is_locked становится True, и все последующие вызовы
    ocr_languages_for() сразу возвращают только этот один язык."""

    CONFIDENCE_THRESHOLD = 0.85

    def __init__(self, tesseract_path, langdetect_to_tesseract, script_to_candidates):
        self._tesseract_path = tesseract_path
        self._langdetect_to_tesseract = langdetect_to_tesseract
        self._script_to_candidates = script_to_candidates
        self._locked_lang = None
        self._installed_langs_cache = None

    @property
    def is_locked(self):
        return self._locked_lang is not None

    def reset(self):
        self._locked_lang = None
        log.info("[ЯЗЫК] Зафиксированный язык сброшен — следующий перевод заново определит язык")

    def installed_langs(self):
        tessdata_path = os.path.join(os.path.dirname(self._tesseract_path), 'tessdata')
        if not os.path.exists(tessdata_path):
            return set()
        return {f.replace('.traineddata', '') for f in os.listdir(tessdata_path) if f.endswith('.traineddata')}

    def candidate_languages(self):
        """Список языков-кандидатов для первого (ещё не зафиксированного)
        OCR-прохода — пересечение установленных в tessdata языков со
        значениями langdetect_to_tesseract.

        Зафиксировать язык можно только если для него есть соответствие в
        этом словаре — ничего другого langdetect вернуть не может. Поэтому
        включать в OCR-проход языки вне словаря смысла не имеет: распознать
        текст на них Tesseract может, но зафиксировать результат для
        последующих быстрых переводов — нет."""
        if self._installed_langs_cache is not None:
            return self._installed_langs_cache

        installed = self.installed_langs()
        candidate_codes = set(self._langdetect_to_tesseract.values())
        langs = sorted(code for code in candidate_codes if code in installed)

        self._installed_langs_cache = '+'.join(langs) if langs else 'eng'
        return self._installed_langs_cache

    def script_filtered_languages(self, prepared_img):
        """Быстрый (доли секунды) OSD-проход Tesseract определяет
        письменность изображения (латиница/кириллица/арабская вязь и т.д.),
        не пытаясь распознать конкретные слова. Зная письменность, список
        языков-кандидатов для основного OCR-прохода можно резко сузить —
        например, с 25 языков до 2 для кириллицы. Количество одновременно
        загруженных языков — главный фактор, влияющий на длительность
        OCR-прохода, поэтому такое сужение даёт заметный прирост скорости.

        Возвращает None при любой неопределённости (OSD не смог определить
        письменность на коротком/малоконтрастном фрагменте, либо
        письменность не входит в script_to_candidates) — в этом случае
        вызывающий код использует полный перечень языков-кандидатов."""
        try:
            osd = pytesseract.image_to_osd(prepared_img, config='--psm 0')
        except Exception as e:
            log.info(f"[ЯЗЫК] OSD (определение письменности) не сработал, использую полный перечень: {e}")
            return None

        match = re.search(r'Script:\s*(\S+)', osd)
        if not match:
            return None

        script = match.group(1)
        installed = self.installed_langs()
        subset = [code for code in self._script_to_candidates.get(script, []) if code in installed]

        if not subset:
            log.info(f"[ЯЗЫК] OSD определил письменность '{script}', но для неё нет известных языков-кандидатов")
            return None

        result = '+'.join(sorted(subset))
        log.info(f"[ЯЗЫК] OSD определил письменность '{script}' — сужаю список кандидатов до: {result}")
        return result

    def ocr_languages_for(self, prepared_img):
        """Возвращает (языки_для_OCR, is_first_pass) с учётом текущей
        блокировки: если язык уже зафиксирован, используется сразу он —
        иначе список кандидатов сужается по письменности через OSD, а если
        и это не удалось — берётся полный перечень поддерживаемых языков."""
        if self.is_locked:
            return self._locked_lang, False
        return (self.script_filtered_languages(prepared_img) or self.candidate_languages()), True

    def detect_and_lock(self, recognized_text):
        """По распознанному тексту определяет реальный язык (через
        langdetect) и фиксирует его — но ТОЛЬКО если модель уверена в
        результате. На грязном/коротком OCR-тексте (опечатки, артефакты)
        langdetect может ошибиться (например принять испанский за
        итальянский из-за похожих окончаний слов) — тогда лучше остаться на
        полном переборе ещё раз, чем зафиксировать неверный язык и потом
        долго получать кривой OCR на каждом переводе."""
        try:
            candidates = detect_langs(recognized_text)
        except Exception as e:
            log.warning(f"Не удалось определить язык текста: {e}")
            self._locked_lang = None
            return

        if not candidates:
            self._locked_lang = None
            return

        top = candidates[0]
        if top.prob < self.CONFIDENCE_THRESHOLD:
            log.info(f"[ЯЗЫК] Низкая уверенность определения ({top.lang}: {top.prob:.2f}) — не фиксирую, ещё раз полный перебор в следующий раз")
            self._locked_lang = None
            return

        tess_code = self._langdetect_to_tesseract.get(top.lang)
        installed = self.installed_langs()

        if tess_code and tess_code in installed:
            self._locked_lang = tess_code
            log.info(f"[ЯЗЫК] Определён и зафиксирован: {top.lang} ({top.prob:.2f}) -> {tess_code}")
        else:
            log.info(f"[ЯЗЫК] Определён как '{top.lang}', но '{tess_code}' не установлен в tessdata — оставляю полный перебор")
            self._locked_lang = None
