import sys
import ctypes
from PyQt6.QtWidgets import QApplication

from .config import APP_USER_MODEL_ID
from .dialogs import InfoDialog
from .app import ScreenTranslatorApp, acquire_single_instance_lock

def main():
    # Приложение задумано как фоновое (иконка в трее, без консоли) —
    # если оно всё же запущено через python.exe с консолью (а не через
    # screen_translator.pyw/pythonw.exe), отсоединяем её, чтобы не
    # висело чёрное окно терминала.
    if sys.platform == 'win32':
        try:
            ctypes.windll.kernel32.FreeConsole()
        except Exception:
            pass
        try:
            # Даёт процессу собственный идентификатор в глазах Windows
            # (а не общий "python.exe") — без этого всплывающие
            # уведомления через трей часто вообще не показываются, а
            # значок в панели задач группируется как обычный Python.
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
        except Exception:
            pass

    _mutex, already_running = acquire_single_instance_lock()
    if already_running:
        # Второй набор глобальных хоткеев всё равно не смог бы
        # зарегистрироваться поверх первого — так что просто сообщаем
        # пользователю, что приложение уже работает, и выходим, не трогая
        # уже запущенный экземпляр.
        app = QApplication(sys.argv)
        dialog = InfoDialog(
            "Screen Translator уже запущен",
            "Приложение уже работает в фоне.\n\n"
            "Смотрите значок в трее внизу справа (у часов), либо нажмите "
            "Ctrl+Alt+T, чтобы перевести.",
            button_text="Понятно"
        )
        dialog.show_centered()
        sys.exit(app.exec())

    ScreenTranslatorApp().run()

if __name__ == "__main__":
    main()
