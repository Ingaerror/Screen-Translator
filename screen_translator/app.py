import sys
import os
import threading
import ctypes
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction

from .config import (
    TESSERACT_PATH, BRONX_IMAGE_PATH, LOG_PATH,
    LANGDETECT_TO_TESSERACT, SCRIPT_TO_TESS_CANDIDATES,
    MOD_ALT, MOD_CONTROL, VK_T, VK_H, VK_Q, VK_R,
    HOTKEY_TRANSLATE_ID, HOTKEY_HIDE_ID, HOTKEY_EXIT_ID, HOTKEY_RESET_LANG_ID,
    SINGLE_INSTANCE_MUTEX_NAME, ERROR_ALREADY_EXISTS,
)
from .signals import TranslateSignals
from .icons import load_rounded_pixmap
from .selector import ScreenSelector
from .dialogs import InfoDialog
from .sidebar import TranslationSidebar
from .ocr_language import OcrLanguageManager
from .translation import ParagraphTranslator, ScreenOcrTranslator
from .hotkeys import HotkeyListener

def acquire_single_instance_lock():
    """Создаёт именованный Windows-мьютекс. Если он уже существует —
    значит, приложение уже запущено в другом процессе. Хэндл — обычное
    системное число (не Python-объект с деструктором), поэтому его не
    нужно ничем "держать живым": ОС освобождает его сама при завершении
    процесса, независимо от того, что происходит с переменной в Python."""
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, SINGLE_INSTANCE_MUTEX_NAME)
    already_running = (ctypes.windll.kernel32.GetLastError() == ERROR_ALREADY_EXISTS)
    return mutex, already_running

class ScreenTranslatorApp:
    """Корень сборки приложения. Создаёт сигналы, окна, иконку в трее и
    хоткеи и связывает их между собой — раньше эти объекты (сигналы,
    сайдбар, иконка трея, окно выделения) были модульными глобальными
    переменными, устанавливаемыми через global из разных функций; здесь
    это обычные атрибуты одного объекта."""

    def __init__(self):
        self.signals = TranslateSignals()
        self.language_manager = OcrLanguageManager(TESSERACT_PATH, LANGDETECT_TO_TESSERACT, SCRIPT_TO_TESS_CANDIDATES)
        self.translation_service = ScreenOcrTranslator(self.signals, self.language_manager, ParagraphTranslator())

        self.qt_app = QApplication(sys.argv)
        self.qt_app.setQuitOnLastWindowClosed(False)

        self.sidebar = TranslationSidebar(self.signals)
        self.sidebar.hide()

        self._selector = None  # существует, только пока пользователь выделяет область
        self.tray_icon = self._build_tray_icon()

        self.signals.trigger_selector.connect(self._open_selection_window)
        self.signals.trigger_exit.connect(self._exit)
        self.signals.trigger_reset_lang.connect(self._reset_language)

        self._hotkeys = HotkeyListener([
            (HOTKEY_TRANSLATE_ID, MOD_CONTROL | MOD_ALT, VK_T, self.signals.trigger_selector.emit),
            (HOTKEY_HIDE_ID, MOD_CONTROL | MOD_ALT, VK_H, self.signals.trigger_hide.emit),
            (HOTKEY_RESET_LANG_ID, MOD_CONTROL | MOD_ALT, VK_R, self.signals.trigger_reset_lang.emit),
            (HOTKEY_EXIT_ID, MOD_CONTROL | MOD_ALT, VK_Q, self.signals.trigger_exit.emit),
        ])

    def run(self):
        threading.Thread(target=self._hotkeys.listen, args=(HOTKEY_EXIT_ID,), daemon=True).start()

        # Окно-приветствие с инструкцией показывается при каждом запуске.
        # Пользователь читает и закрывает его сам (крестиком или кнопкой) —
        # закрытие НЕ выключает приложение, оно остаётся работать в трее.
        self._welcome_dialog = InfoDialog(
            "Переводчик запущен",
            "Приложение работает в фоне — значок в трее (внизу справа "
            "у часов, возможно под стрелочкой «показать скрытые значки»).\n\n"
            "Горячие клавиши:\n"
            "Ctrl+Alt+T — выделить область экрана и перевести\n"
            "Ctrl+Alt+H — скрыть окно перевода\n"
            "Ctrl+Alt+R — сбросить язык, если распознаётся неверно\n"
            "Ctrl+Alt+Q — выключить приложение полностью\n\n"
            "Значок в трее: левый клик — то же, что Ctrl+Alt+T; "
            "правый клик — меню со всеми действиями.\n\n"
            "Закройте это окно — можно свободно пользоваться приложением. "
            "Если захотите выключить его — нажмите Ctrl+Alt+Q или выберите "
            "«Выход» в меню значка в трее."
        )
        self._welcome_dialog.show_centered()

        sys.exit(self.qt_app.exec())

    def _open_selection_window(self):
        self._selector = ScreenSelector(self._start_translation)

    def _start_translation(self, rect):
        threading.Thread(target=self.translation_service.translate_region, args=(rect,), daemon=True).start()

    def _reset_language(self):
        self.language_manager.reset()
        self.signals.notify.emit("Язык сброшен", "Следующий перевод заново определит язык (будет чуть медленнее).")

    def _exit(self):
        QApplication.quit()

    def _build_tray_icon(self):
        """Создаёт иконку в системном трее с меню — приложение работает без
        консоли и без видимого окна, пока пользователь не вызовет перевод
        (хоткеем или кликом по иконке в трее)."""
        tray = QSystemTrayIcon(QIcon(load_rounded_pixmap(BRONX_IMAGE_PATH, 64)))
        tray.setToolTip("Screen Translator — Ctrl+Alt+T: выделить и перевести")

        menu = QMenu()

        action_translate = QAction("Выделить и перевести   (Ctrl+Alt+T)", menu)
        action_translate.triggered.connect(lambda: self.signals.trigger_selector.emit())
        menu.addAction(action_translate)

        action_hide = QAction("Скрыть окно перевода   (Ctrl+Alt+H)", menu)
        action_hide.triggered.connect(lambda: self.signals.trigger_hide.emit())
        menu.addAction(action_hide)

        action_reset = QAction("Сбросить язык OCR   (Ctrl+Alt+R)", menu)
        action_reset.triggered.connect(lambda: self.signals.trigger_reset_lang.emit())
        menu.addAction(action_reset)

        menu.addSeparator()

        action_log = QAction("Открыть лог", menu)
        action_log.triggered.connect(lambda: os.startfile(LOG_PATH))
        menu.addAction(action_log)

        menu.addSeparator()

        action_exit = QAction("Выход   (Ctrl+Alt+Q)", menu)
        action_exit.triggered.connect(self._exit)
        menu.addAction(action_exit)

        tray.setContextMenu(menu)

        def on_activated(reason):
            # Обычный (левый) клик по иконке — сразу начать выделение
            # области, как по хоткею. Меню (правый клик) обрабатывается
            # setContextMenu.
            if reason == QSystemTrayIcon.ActivationReason.Trigger:
                self.signals.trigger_selector.emit()

        tray.activated.connect(on_activated)

        def show_notification(title, message):
            tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 5000)

        self.signals.notify.connect(show_notification)

        tray.show()
        return tray
