from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt

DIALOG_STYLESHEET = """
    QWidget {
        background-color: #1e1e1e;
        color: #e0e0e0;
        font-family: 'Segoe UI', sans-serif;
    }
    QPushButton {
        background-color: #2d6cdf;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 9px 22px;
        font-size: 14px;
    }
    QPushButton:hover {
        background-color: #3a7bff;
    }
"""

class InfoDialog(QWidget):
    """Информационное окно приложения: заголовок, текст и кнопка закрытия
    на тёмном фоне. Используется и для окна-приветствия при запуске, и
    для сообщения о том, что приложение уже запущено — оба случая должны
    выглядеть одинаково, а не как два разных диалога. Закрытие окна не
    влияет на работу приложения в фоне."""
    def __init__(self, title, body_text, button_text="Понятно, закрыть"):
        super().__init__()
        self.setWindowTitle(title)
        self.setFixedSize(440, 400)
        self.setStyleSheet(DIALOG_STYLESHEET)

        layout = QVBoxLayout()
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(14)

        title_label = QLabel(title)
        title_label.setStyleSheet("font-size: 19px; font-weight: bold;")
        layout.addWidget(title_label)

        body = QLabel(body_text)
        body.setWordWrap(True)
        layout.addWidget(body)

        layout.addStretch()

        close_btn = QPushButton(button_text)
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignRight)

        self.setLayout(layout)

    def show_centered(self):
        screen = QApplication.primaryScreen().geometry()
        self.move((screen.width() - self.width()) // 2, (screen.height() - self.height()) // 2)
        self.show()
        self.raise_()
        self.activateWindow()
