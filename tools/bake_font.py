"""Bake the build's font sheet from the Ark Pixel TTF, once: fonts/ark12.txt is what the build reads.

usage: python -X utf8 tools/bake_font.py ark-pixel-12px-proportional-latin.ttf
Source and licence: docs/fonts.md. Format: one "= CHAR ADVANCE" line per glyph, then ROWS rows of . and #.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "fonts/ark12.txt"
SIZE, ROWS = 12, 12
CHARS = "".join(map(chr, range(0x20, 0x7F))) + "–—é×♥★♪"


def main():
    font = ImageFont.truetype(sys.argv[1], SIZE)
    top = font.getbbox("(")[1]
    missing = font.getmask("\U0010FFFE", mode="1").getbbox()
    out = []
    for c in CHARS:
        adv = round(font.getlength(c))
        im = Image.new("1", (adv + 8, 40))
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((4, 10), c, font=font, fill=1)
        box = im.getbbox()
        if box is None and c != " ":
            sys.exit(f"no glyph for {c!r} (missing-glyph box: {missing})")
        if box and (box[0] < 4 or box[2] > 4 + adv or box[1] < 10 + top - 1 or box[3] > 10 + top + ROWS):
            sys.exit(f"{c!r} leaves its cell: {box}, advance {adv}, top {top}")
        out.append(f"= {c} {adv}")
        out += ["".join(".#"[bool(im.getpixel((4 + x, 10 + top + y)))] for x in range(adv)) for y in range(ROWS)]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"{OUT.relative_to(ROOT).as_posix()}: {len(CHARS)} glyphs")


if __name__ == "__main__":
    main()
