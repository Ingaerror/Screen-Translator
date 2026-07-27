import ctypes
from ctypes import wintypes

class HotkeyListener:
    """Регистрирует глобальные хоткеи Windows и вызывает привязанные к ним
    обработчики. bindings — список кортежей (id, modifiers, virtual_key,
    handler); listen() — блокирующий цикл сообщений, предназначен для
    запуска в отдельном потоке. Останавливается, когда сработал хоткей
    exit_hotkey_id, и снимает регистрацию всех хоткеев при выходе."""

    WM_HOTKEY = 0x0312

    def __init__(self, bindings):
        self._bindings = bindings

    def listen(self, exit_hotkey_id):
        user32 = ctypes.windll.user32
        for hotkey_id, modifiers, vk, _handler in self._bindings:
            user32.RegisterHotKey(None, hotkey_id, modifiers, vk)

        handlers = {hotkey_id: handler for hotkey_id, _modifiers, _vk, handler in self._bindings}

        try:
            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                if msg.message == self.WM_HOTKEY and msg.wParam in handlers:
                    handlers[msg.wParam]()
                    if msg.wParam == exit_hotkey_id:
                        break
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            for hotkey_id, _modifiers, _vk, _handler in self._bindings:
                user32.UnregisterHotKey(None, hotkey_id)
