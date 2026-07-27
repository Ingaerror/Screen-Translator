"""Строит app_icon.ico из bronx.jpg — используется для ярлыков установщика
и как иконка exe (см. ScreenTranslator.spec). Тот же квадратный кроп и маска
скруглённых углов применяется в screen_translator.py для иконки в трее, чтобы
оба места использовали одинаково подготовленное изображение.
"""
from PIL import Image, ImageDraw
import os

SOURCE_IMAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bronx.jpg")
OUTPUT_ICON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_icon.ico")
SIZES = [16, 32, 48, 64, 128, 256]


def make_rounded_square(source_path, size):
    img = Image.open(source_path).convert("RGBA")

    # Кроп по центру до квадрата, чтобы прямоугольное фото не искажалось при масштабировании
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    img = img.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)

    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=size // 5, fill=255)

    result = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    result.paste(img, (0, 0), mask)
    return result


if __name__ == "__main__":
    # Pillow's ICO writer downsamples the image passed to save() to each
    # requested size in `sizes` — it does not use images smaller than the
    # target size, silently dropping any size larger than the base image.
    # The base image must therefore be the LARGEST size, not the smallest.
    largest = make_rounded_square(SOURCE_IMAGE, max(SIZES))
    largest.save(OUTPUT_ICON, format="ICO", sizes=[(s, s) for s in SIZES])
    print("Saved:", OUTPUT_ICON)
