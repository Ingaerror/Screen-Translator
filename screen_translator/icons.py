from PyQt6.QtGui import QPainter, QPainterPath, QColor, QPixmap
from PyQt6.QtCore import Qt

def load_rounded_pixmap(path, size, fallback_color=QColor(30, 90, 200)):
    """Загружает изображение по пути path, обрезает его по центру до
    квадрата, масштабирует до size x size и накладывает маску со
    скруглёнными углами. Если файл недоступен, использует сплошную
    заливку той же формы и размера — так вызывающий код может
    рассчитывать на результат независимо от наличия картинки."""
    source = QPixmap(path)
    if source.isNull():
        source = QPixmap(size, size)
        source.fill(fallback_color)

    side = min(source.width(), source.height())
    cropped = source.copy(
        (source.width() - side) // 2,
        (source.height() - side) // 2,
        side, side
    ).scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

    result = QPixmap(size, size)
    result.fill(Qt.GlobalColor.transparent)

    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    clip_path = QPainterPath()
    clip_path.addRoundedRect(0, 0, size, size, size // 5, size // 5)
    painter.setClipPath(clip_path)
    painter.drawPixmap(0, 0, cropped)
    painter.end()
    return result
