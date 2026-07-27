"""Пути, константы и настройка логирования — общее состояние, на которое
опираются остальные модули пакета, без какой-либо логики."""
import sys
import os
import logging
from logging.handlers import RotatingFileHandler
import pytesseract

# Packaged builds ship a portable copy of Tesseract next to the exe (see
# installer_src/ScreenTranslator.iss); running from source falls back to a
# system-wide install instead.
if getattr(sys, 'frozen', False):
    _APP_DIR = os.path.dirname(sys.executable)
else:
    _APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_BUNDLED_TESSERACT = os.path.join(_APP_DIR, 'tesseract', 'tesseract.exe')
_SYSTEM_TESSERACT = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
TESSERACT_PATH = _BUNDLED_TESSERACT if os.path.exists(_BUNDLED_TESSERACT) else _SYSTEM_TESSERACT
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

BRONX_IMAGE_PATH = os.path.join(_APP_DIR, 'bronx.jpg')

# Приложение работает без консоли (см. main.py и screen_translator.pyw),
# поэтому все print() заменены на логирование в файл — вся техническая
# информация (тайминги, определение языка, ошибки) никуда не пропадает,
# её можно посмотреть через пункт "Открыть лог" в меню трея.
LOG_DIR = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'ScreenTranslator')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_PATH = os.path.join(LOG_DIR, 'screen_translator.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[RotatingFileHandler(LOG_PATH, maxBytes=2_000_000, backupCount=3, encoding='utf-8')]
)
log = logging.getLogger('screen_translator')

# Соответствие кодов langdetect (определяет язык по тексту) кодам
# Tesseract (используются для OCR). Список можно расширять по мере
# добавления поддержки новых языков.
LANGDETECT_TO_TESSERACT = {
    'en': 'eng', 'ru': 'rus', 'es': 'spa', 'fr': 'fra', 'de': 'deu',
    'it': 'ita', 'pt': 'por', 'ja': 'jpn', 'ko': 'kor', 'zh-cn': 'chi_sim',
    'zh-tw': 'chi_tra', 'nl': 'nld', 'pl': 'pol', 'tr': 'tur', 'ar': 'ara',
    'th': 'tha', 'vi': 'vie', 'id': 'ind', 'uk': 'ukr', 'cs': 'ces',
    'sv': 'swe', 'fi': 'fin', 'el': 'ell', 'he': 'heb', 'hi': 'hin',
}

# Группировка языков-кандидатов по письменности (то, что Tesseract OSD
# умеет определять за доли секунды через osd.traineddata). Используется,
# чтобы ещё сильнее сузить список языков для первого OCR-прохода —
# см. ocr_language.OcrLanguageManager.script_filtered_languages().
SCRIPT_TO_TESS_CANDIDATES = {
    'Latin': ['eng', 'spa', 'fra', 'deu', 'ita', 'por', 'nld', 'pol',
              'tur', 'ces', 'swe', 'fin', 'ind', 'vie'],
    'Cyrillic': ['rus', 'ukr'],
    'Arabic': ['ara'],
    'Greek': ['ell'],
    'Hebrew': ['heb'],
    'Thai': ['tha'],
    'Devanagari': ['hin'],
    'Han': ['chi_sim', 'chi_tra'],
    'Japanese': ['jpn'],
    'Hangul': ['kor'],
}

# Константы для Windows API
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002

VK_T = 0x54  # Клавиша T (Перевод)
VK_H = 0x48  # Клавиша H (Скрыть окно)
VK_Q = 0x51  # Клавиша Q (Выход)
VK_R = 0x52  # Клавиша R (Сбросить зафиксированный язык OCR)

HOTKEY_TRANSLATE_ID = 1
HOTKEY_HIDE_ID = 2
HOTKEY_EXIT_ID = 3
HOTKEY_RESET_LANG_ID = 4

SINGLE_INSTANCE_MUTEX_NAME = "ScreenTranslator_SingleInstance_Mutex_8F2C1A"
APP_USER_MODEL_ID = "ScreenTranslator.App"
ERROR_ALREADY_EXISTS = 183
