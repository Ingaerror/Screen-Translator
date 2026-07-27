from PyQt6.QtWidgets import QApplication, QWidget, QTextEdit, QVBoxLayout
from PyQt6.QtGui import QTextDocument
from PyQt6.QtCore import Qt, QPoint

class TranslationSidebar(QWidget):
    def __init__(self, signals):
        super().__init__()

        screen = QApplication.primaryScreen().size()
        self.win_width = int(screen.width() * 0.25)
        self.win_height = int(screen.height() * 0.40)

        self.setGeometry(screen.width() - self.win_width - 20, 50, self.win_width, self.win_height)
        self.setMinimumSize(250, 180)

        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self.text_area = QTextEdit(self)
        self.text_area.setReadOnly(True)

        self.text_area.setStyleSheet("""
            QTextEdit {
                background-color: rgba(20, 20, 20, 230);
                color: #e0e0e0;
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 12px;
                padding: 15px;
            }
            QScrollBar:vertical {
                width: 4px;
                background: transparent;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 45);
                border-radius: 2px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                background: none;
            }
        """)

        layout = QVBoxLayout()
        layout.addWidget(self.text_area)
        layout.setContentsMargins(12, 12, 12, 12)
        self.setLayout(layout)

        self._drag_position = QPoint()
        self._resize_margin = 15
        self._resize_mode = None
        self.current_raw_text = ""

        signals.status_update.connect(self.show_status)
        signals.text_ready.connect(self.show_text)
        signals.trigger_hide.connect(self.hide_window)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            self._resize_mode = self._get_resize_mode(pos)

            if self._resize_mode:
                self._drag_position = event.globalPosition().toPoint()
            else:
                self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        pos = event.position().toPoint()
        global_pos = event.globalPosition().toPoint()

        if not event.buttons():
            mode = self._get_resize_mode(pos)
            if mode in ["left", "right"]: self.setCursor(Qt.CursorShape.SizeHorCursor)
            elif mode in ["top", "bottom"]: self.setCursor(Qt.CursorShape.SizeVerCursor)
            elif mode in ["top-left", "bottom-right"]: self.setCursor(Qt.CursorShape.SizeFDiagCursor)
            elif mode in ["top-right", "bottom-left"]: self.setCursor(Qt.CursorShape.SizeBDiagCursor)
            else: self.setCursor(Qt.CursorShape.ArrowCursor)
            return

        if event.buttons() == Qt.MouseButton.LeftButton:
            if self._resize_mode:
                rect = self.geometry()
                delta = global_pos - self._drag_position
                self._drag_position = global_pos

                if "right" in self._resize_mode: rect.setRight(rect.right() + delta.x())
                if "left" in self._resize_mode: rect.setLeft(rect.left() + delta.x())
                if "bottom" in self._resize_mode: rect.setBottom(rect.bottom() + delta.y())
                if "top" in self._resize_mode: rect.setTop(rect.top() + delta.y())

                if rect.width() >= self.minimumWidth() and rect.height() >= self.minimumHeight():
                    self.setGeometry(rect)
            else:
                self.move(global_pos - self._drag_position)
            event.accept()

    def _get_resize_mode(self, pos):
        w, h = self.width(), self.height()
        m = self._resize_margin
        left, right = pos.x() < m, pos.x() > w - m
        top, bottom = pos.y() < m, pos.y() > h - m

        if left and top: return "top-left"
        if right and top: return "top-right"
        if left and bottom: return "bottom-left"
        if right and bottom: return "bottom-right"
        if left: return "left"
        if right: return "right"
        if top: return "top"
        if bottom: return "bottom"
        return None

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.current_raw_text:
            self.update_font_size_for_current_text()

    def show_status(self, text):
        self.current_raw_text = ""
        html = f"<div style='font-family: Segoe UI, sans-serif; font-size: 15px; color: #888888; text-align: center; margin-top: 30px;'>{text}</div>"
        self.text_area.setHtml(html)
        self.show()

    def show_text(self, html_text):
        self.current_raw_text = html_text
        self.update_font_size_for_current_text()
        self.show()

    def update_font_size_for_current_text(self):
        target_font_size = 22
        padding_offset = 50

        usable_width = max(50, self.width() - padding_offset)
        usable_height = max(50, self.height() - padding_offset)

        doc = QTextDocument()
        doc.setTextWidth(usable_width)

        while target_font_size > 14:
            test_html = f"""
            <div style="font-family: 'Georgia', serif; font-size: {target_font_size}px; text-align: justify; line-height: 1.4;">
                {self.current_raw_text}
            </div>
            """
            doc.setHtml(test_html)
            if doc.size().height() < usable_height:
                break
            target_font_size -= 1

        final_html = f"""
        <div style="font-family: 'Georgia', serif; font-size: {target_font_size}px; text-align: justify; line-height: 1.4;">
            {self.current_raw_text}
        </div>
        """
        self.text_area.setHtml(final_html)

    def hide_window(self):
        self.hide()
