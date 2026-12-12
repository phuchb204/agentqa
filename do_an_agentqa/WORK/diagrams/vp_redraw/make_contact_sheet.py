"""Tao contact sheet tu preview/*.png de ra soat nhanh 43 hinh."""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PREVIEW = ROOT / "preview"


def label(path: Path) -> str:
    m = re.match(r"Hinh_([0-9.]+[a-z]?)_", path.name)
    return f"Hình {m.group(1)}" if m else path.stem


def main() -> None:
    files = sorted(PREVIEW.glob("*.png"), key=lambda p: [float(x) if x.replace('.', '', 1).isdigit() else 0
                                                          for x in re.findall(r"[0-9.]+", p.name)[:1]])
    if not files:
        raise SystemExit("Chưa có preview/*.png")
    cols, cell_w, cell_h, pad = 3, 520, 440, 18
    per_sheet = 9
    font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 18)
    sheets = (len(files) + per_sheet - 1) // per_sheet
    for s in range(sheets):
        chunk = files[s * per_sheet:(s + 1) * per_sheet]
        rows = (len(chunk) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * (cell_w + pad) + pad,
                                   rows * (cell_h + pad) + pad), "white")
        draw = ImageDraw.Draw(canvas)
        for i, p in enumerate(chunk):
            im = Image.open(p).convert("RGB")
            im.thumbnail((cell_w, cell_h - 26))
            x = pad + (i % cols) * (cell_w + pad)
            y = pad + (i // cols) * (cell_h + pad)
            canvas.paste(im, (x + (cell_w - im.width) // 2, y + 24))
            draw.text((x + 4, y + 2), label(p), fill="black", font=font)
        out = ROOT / f"contact_sheet_{s + 1}.png"
        canvas.save(out)
        print(out)


if __name__ == "__main__":
    main()
