"""윈도우 아이콘(packaging/icon.ico)을 그린다: 파란 바탕에 편성표 칸.

실행: python packaging/make_icon.py   (Pillow 필요 — requirements.txt에 포함)
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

OUT_ICO = Path(__file__).resolve().parent / "icon.ico"
SIZES = [16, 24, 32, 48, 64, 128, 256]
BLUE, WHITE, PALE = "#2A6FF3", "#FFFFFF", "#A9C7FF"


def draw(size: int = 1024) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    u = size / 16
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=3 * u, fill=BLUE)
    for row in range(3):
        for col in range(3):
            x, y = (2.5 + col * 4) * u, (2.5 + row * 4) * u
            d.rounded_rectangle((x, y, x + 3 * u, y + 3 * u), radius=0.6 * u,
                                fill=WHITE if (row + col) % 2 == 0 else PALE)
    return img


if __name__ == "__main__":
    draw().save(OUT_ICO, sizes=[(s, s) for s in SIZES])
    print(f"아이콘: {OUT_ICO}")
