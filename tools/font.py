"""The English font (fonts/ark12.txt, docs/fonts.md): measuring, wrapping and drawing.

A dialogue line is a 256 x 15 one-bit picture, a menu phrase a 16 px high picture of palette indices. Text starts one
pixel in, because the outline (tools/asm/text.asm, menu()) needs that pixel.
"""
import functools
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "fonts/ark12.txt"
ROWS = 12         # rows of a glyph
TOP = 2           # its first row inside the 15 of a line
LINE_H = 15
LEFT = 1
SHORT = 0.3       # part of the full width below which the last line of a paragraph counts as short
THIN = "\u2009"  # thin space, 3 px: only for a label that is a few pixels too wide
SAME = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "…": "...", "　": "  "})
FILL, EDGE, SHINE = 3, 5, 15  # palette indices of the game's own menu letters: body, outline, light upper part


@functools.cache
def glyphs(bold=False):
    """char -> bool array ROWS x advance."""
    out, char, rows = {}, None, []
    for ln in SHEET.read_text(encoding="utf-8").splitlines() + ["= "]:
        if ln.startswith("= "):
            if char is not None:
                g = np.array([[c == "#" for c in r] for r in rows], bool)
                if bold and char != " ":  # two pixels wide strokes
                    g = np.pad(g, ((0, 0), (0, 1)))
                    g[:, 1:] |= g[:, :-1].copy()
                out[char] = g
            char, rows = ln[2:3], []
        else:
            rows.append(ln)
    out[THIN] = np.zeros((ROWS, 3), bool)
    return out


def width(text, bold=False):
    """Pixels from the first to past the last glyph (without LEFT). An unknown character is a KeyError."""
    g = glyphs(bold)
    return sum(g[c].shape[1] for c in text.translate(SAME))


def bits(text, w, h=LINE_H, bold=False):
    """The text as a bool array h x w; ValueError when it is wider, outline included."""
    if LEFT + width(text, bold) > w:
        raise ValueError(f"{text!r} is {width(text, bold)} px wide, {w - LEFT} fit")
    out, x = np.zeros((h, w), bool), LEFT
    for c in text.translate(SAME):
        g = glyphs(bold)[c]
        out[TOP:TOP + ROWS, x:x + g.shape[1]] |= g
        x += g.shape[1]
    return out


def outline(b):
    """The pixels around b, b itself left out."""
    p = np.pad(b, 1)
    near = np.zeros_like(p)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(p, (dy, dx), (0, 1))
    return near[1:-1, 1:-1] & ~b


def menu(text, bold=False, shift=0):
    """A phrase in the game's menu colours: palette indices, 16 rows, a multiple of 16 px wide; shift: px in front."""
    w = -(-(shift + LEFT + width(text, bold) + 1) // 16) * 16
    b = np.roll(bits(text, w, 16, bold), shift, 1)
    out = np.where(b, FILL, 0).astype(np.uint8)
    if bold:
        out[:TOP + 4][b[:TOP + 4]] = SHINE
    out[outline(b)] = EDGE
    return out


def fill(part, w):
    """One paragraph, each line as full as it gets. Spaces in front of it stay: they indent its first line."""
    out, line = [], ""
    indent = len(part) - len(part.lstrip(" "))
    words = part[indent:].split(" ")
    for word in [" " * indent + words[0]] + words[1:]:
        new = f"{line} {word}" if line else word
        if width(new) > w:
            if width(word) > w:
                raise ValueError(f"{word!r} is wider than {w} px")
            out.append(line)
            new = word
        line = new
    return out + [line]


def wrap(text, w):
    """Break text into lines of at most w pixels at spaces; "\\n" breaks too. A word wider than w is a ValueError.
    Where the last line of a paragraph would be short (a lone word), the lines are made as even as they can be."""
    out = []
    for part in text.split("\n"):
        lines = fill(part, w)
        if len(lines) > 1 and width(lines[-1]) < w * SHORT:
            widest = max(map(width, part.split(" ")))
            for narrow in range(w - 1, widest - 1, -1):
                even = fill(part, narrow)
                if len(even) > len(lines):
                    break
                lines = even
        out += lines
    return out
