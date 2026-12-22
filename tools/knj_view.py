"""Render .KNJ files (runs of 16x15 1bpp glyph cells, 30 bytes each) to PNG.

usage: python -X utf8 tools/knj_view.py OUT.png FILE.KNJ.. [--cols 16] [--zoom 2] [--pad 1]
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

CELL_W, CELL_H, CELL_BYTES = 16, 15, 30


def cells(data):
    return [data[i:i + CELL_BYTES] for i in range(0, len(data) - CELL_BYTES + 1, CELL_BYTES)]


def cell_image(cell):
    return Image.frombytes("1", (CELL_W, CELL_H), bytes(cell)).convert("L")


def render(data, cols, zoom, pad, title=""):
    cs = cells(data)
    rows = -(-len(cs) // cols)
    left, top = 28, 14
    step_x, step_y = CELL_W * zoom + pad, CELL_H * zoom + pad
    im = Image.new("L", (left + cols * step_x, top + rows * step_y), 60)
    d = ImageDraw.Draw(im)
    d.text((2, 1), f"{title}  {len(cs)} cells", fill=255)
    for i, c in enumerate(cs):
        x, y = left + i % cols * step_x, top + i // cols * step_y
        im.paste(cell_image(c).resize((CELL_W * zoom, CELL_H * zoom), Image.NEAREST), (x, y))
        if i % cols == 0:
            d.text((2, y + 2), f"{i:03x}", fill=200)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--cols", type=int, default=16)
    ap.add_argument("--zoom", type=int, default=2)
    ap.add_argument("--pad", type=int, default=1)
    a = ap.parse_args()
    ims = [render(Path(f).read_bytes(), a.cols, a.zoom, a.pad, Path(f).stem) for f in a.files]
    sheet = Image.new("L", (sum(i.width + 8 for i in ims), max(i.height for i in ims)), 0)
    x = 0
    for i in ims:
        sheet.paste(i, (x, 0))
        x += i.width + 8
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == "__main__":
    main()
