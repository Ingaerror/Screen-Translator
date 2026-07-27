from PyQt6.QtCore import QObject, pyqtSignal

class TranslateSignals(QObject):
    status_update = pyqtSignal(str)
    text_ready = pyqtSignal(str)
    trigger_selector = pyqtSignal()
    trigger_hide = pyqtSignal()
    trigger_exit = pyqtSignal()
    trigger_reset_lang = pyqtSignal()
    notify = pyqtSignal(str, str)  # (заголовок, текст) — показать всплывающее уведомление Windows
