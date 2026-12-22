"""The Japanese that is drawn as graphics, redrawn in English (survey: docs/re/graphics.md).

    python -X utf8 tools/gfx.py make [NAME..]   # draw again -> gfx/*.png (needs Pillow + numpy, fonts/*.ttf)
    python -X utf8 tools/gfx.py view OUTDIR     # before | after of every texture in its own colours
    python -X utf8 tools/gfx.py check           # every row of the survey has its English, and nothing else changed

gfx/NAME.png holds only the pixels that change (grey = palette index, alpha 0 = keep the original), so the repo carries
no original art. The build calls insert(): it needs those files, not the fonts.
"""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import font
import tex
from exe import BASE, NAME

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
OUT = ROOT / "gfx"
SS = 8  # the letters are drawn this many times larger and scaled down

# name: (disc path or EXE address, palette address, size in the EXE)
TEXTURES = {
    "MEINT": ("CNFG/MEINT.TEX", 0x80088980, None),
    "FDAI": ("CNFG/FDAI.TEX", 0x80088980, None),
    "TIBG1": ("CNFG/TIBG1.TEX", 0x80087080, None),
    "TIBG2": ("CNFG/TIBG2.TEX", 0x80087080, None),
    "CBA": ("TEX2/CBA.TEX", 0x8007CA80, None),
    "GAO": ("END/GAO.TEX", 0x80088820, None),
    "KAO": (0x800D7550, None, (256, 240)),
    "COMBO": (0x8012C5DC, None, (256, 32)),
}
# Cells moved to a wider free place of their texture: frame record -> (old bytes, new bytes) of u, v, origin, ?, w, h.
FRAMES = {
    0x800733C0: ("8000989800201000", "b800989800281000"),  # Chain (the game centres these three by their size)
    0x800733CC: ("a000989800201000", "d010989800281000"),  # Cross
    0x800733D8: ("c000989800201000", "8000989800381000"),  # Surround
    0x8007369C: ("a020342c00401800", "a020342c005f1800"),  # Nino-kun's
    0x800736C4: ("2040342c00601800", "2040342c00741800"),  # Kagamiko-chan's
    0x800736EC: ("8040342c00401800", "9440342c005f1800"),  # Giant-kun's
    0x80073714: ("0060342c00501800", "0060342c006c1800"),  # Hanako-san's
    0x8007373C: ("5060342c00701800", "6c60342c00711800"),  # Red Mantle's
    0x80073764: ("0078342c00602800", "0078342c00682800"),  # Blue Hanten Nee-san's
    0x8007378C: ("c060342c003f1800", "7880342c00741800"),  # The Chairman's
}


# ---- reading and writing the textures ----

def load(name, tree=TREE):
    """The texture's indices, a writable array."""
    where, _, size = TEXTURES[name]
    if size is None:
        w, h, _, px = tex.load(Path(tree) / where)
        return np.frombuffer(px, np.uint8).reshape(h, w).copy()
    exe = (Path(tree) / NAME).read_bytes()
    w, h = size
    at = where - BASE
    if exe[at:at + 16] != b"".join(v.to_bytes(4, "little") for v in (w, 0, h, 0)):
        raise ValueError(f"no {w}x{h} texture at {where:08X}")
    b = np.frombuffer(exe, np.uint8, w * h // 2, at + 16)
    return np.stack([b & 15, b >> 4], 1).reshape(h, w).copy()


def palette(name, tree=TREE):
    """RGB of every index; greys where the game's palette is not known. Colour 0 is see-through."""
    at = TEXTURES[name][1]
    if at is None:
        return np.stack([np.arange(16) * 17] * 3, 1).astype(np.uint8)
    n = 256 if TEXTURES[name][0].startswith("CNFG") else 16
    v = np.frombuffer((Path(tree) / NAME).read_bytes(), "<u2", n, at - BASE).astype(int)
    return np.stack([(v >> s & 31) * 255 // 31 for s in (0, 5, 10)], 1).astype(np.uint8)


def edit(name):
    """(changed mask, new indices) from gfx/NAME.png."""
    a = np.asarray(Image.open(OUT / f"{name}.png").convert("LA"))
    return a[..., 1] > 0, a[..., 0]


def insert(tree, exe):
    """Put every redraw on the disc: .TEX files in the tree, the two EXE textures and the moved cells through exe."""
    for name, (where, _, size) in TEXTURES.items():
        px = load(name, tree)
        mask, new = edit(name)
        if mask.shape != px.shape:
            raise ValueError(f"gfx/{name}.png is {mask.shape[::-1]}, the texture {px.shape[::-1]}")
        px[mask] = new[mask]
        h, w = px.shape
        if size is None:
            path = Path(tree) / where
            tex.save(path, w, h, tex.load(path)[2], px.tobytes())
        else:
            flat = px.ravel()
            exe.write(where + 16, (flat[0::2] | flat[1::2] << 4).tobytes(), f"redrawn {name}")
    for at, (old, new) in FRAMES.items():
        if exe.data[at - BASE:at - BASE + 8].hex() != old:
            raise ValueError(f"frame record {at:08X} is not what it was")
        exe.write(at, bytes.fromhex(new), "redrawn cell")


# ---- drawing ----

def letters(text, face, height, width=None, gap=0.0):
    """Coverage (0..1) of one line of text: capitals `height` px high, squeezed to `width` px if it is wider."""
    path = str(ROOT / "fonts" / f"{face}.ttf")
    f = ImageFont.truetype(path, 200)
    top, bottom = f.getbbox("H")[1::2]
    f = ImageFont.truetype(path, round(200 * height * SS / (bottom - top)))
    x, placed = 0.0, []
    for ch in text:
        placed.append((x, ch))
        x += f.getlength(ch) + gap * SS
    b = f.getbbox(text)[3]
    pad = 4 * SS
    im = Image.new("L", (int(x) + 2 * pad + b, b + 2 * pad))
    d = ImageDraw.Draw(im)
    for px, ch in placed:
        d.text((pad + px, pad), ch, 255, font=f)
    l, t, r, b = im.getbbox()
    im = im.crop((l, t, r, b))
    w, h = im.width / SS, im.height / SS
    if width and w > width:
        w = width
    size = max(1, round(w)), max(1, round(h))
    return np.asarray(im.resize(size, Image.BOX), float) / 255


def pixels(text, bold=False, space=None):
    """One line in the game font (fonts/ark12.txt), cut to its ink. space: width of a blank. (mask, top): its first
    row counted from the top of the capitals."""
    glyphs = dict(font.glyphs(bold))
    if space is not None:
        glyphs[" "] = np.zeros((font.ROWS, space), bool)
    m = np.concatenate([COPYRIGHT if c == "©" else glyphs[c] for c in text], 1)
    y, x = np.nonzero(m)
    return m[y.min():y.max() + 1, x.min():x.max() + 1], int(y.min()) - 1


COPYRIGHT = np.array([[c == "#" for c in row] for row in (
    "............", "...#####....", "..#.....#...", ".#..###..#..", ".#.#...#.#..", ".#.#.....#..", ".#.#...#.#..",
    ".#..###..#..", "..#.....#...", "...#####....", "............", "............")])


def place(shape, cover, x, y):
    """The coverage on an empty canvas of this shape with its top left at x, y; it has to fit."""
    h, w = cover.shape
    if x < 0 or y < 0 or x + w > shape[1] or y + h > shape[0]:
        raise ValueError(f"{w}x{h} letters at {x},{y} do not fit {shape[1]}x{shape[0]}")
    out = np.zeros(shape)
    out[y:y + h, x:x + w] = cover
    return out


def grow(mask, r=1, corners=True):
    """The mask r pixels fatter."""
    for _ in range(r):
        p = np.pad(mask, 1)
        out = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        if corners:
            out |= p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
        mask = out
    return mask


def shift(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        mask[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def fill(px, hole, rgb, src=None, r=3, reach=24):
    """Paint over the hole with the picture around it: the rim pixel with the most known neighbours first, each copied
    from the place at most `reach` px away (within src) whose surroundings look most like its own."""
    px, hole = px.copy(), hole.copy()
    h, w = px.shape
    pal = rgb.astype(np.float32)
    unlike = ((pal[:, None] - pal[None]) ** 2).sum(-1)  # between two indices
    side = 2 * r + 1
    windows = np.lib.stride_tricks.sliding_window_view
    ok = windows(~hole & (True if src is None else src), (side, side)).all((2, 3))
    sy, sx = np.nonzero(ok)
    patches = windows(px, (side, side))[sy, sx].copy()
    sy, sx = sy + r, sx + r
    count = windows(np.pad(~hole, r).astype(int), (side, side)).sum((2, 3))
    while hole.any():
        y, x = np.unravel_index(np.argmax(np.where(hole, count, -1)), hole.shape)
        near = np.nonzero((abs(sy - y) <= reach) & (abs(sx - x) <= reach))[0]
        if not len(near):
            near = np.arange(len(sy))
        yy, xx = np.mgrid[y - r:y + r + 1, x - r:x + r + 1]
        use = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
        use[use] = ~hole[yy[use], xx[use]]
        cost = unlike[patches[near][:, use], px[yy[use], xx[use]]].sum(1)
        cost += ((sy[near] - y) ** 2 + (sx[near] - x) ** 2) * 2.0
        px[y, x] = patches[near[np.argmin(cost)], r, r]
        hole[y, x] = False
        count[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1] += 1
    return px


def nearest(rgb, pal, allowed):
    """The allowed palette index next to each colour."""
    allowed = np.asarray(sorted(allowed))
    d = ((rgb[..., None, :] - pal[allowed].astype(float)) ** 2).sum(-1)
    return allowed[np.argmin(d, -1)].astype(np.uint8)


# ---- the title screen ----

NAVY = 69
LOGO_TOP, LOGO_BASE, X_HEIGHT = 12, 76, 38  # rows of the logo picture (176x80): top of J, baseline, top of small letters


def goo(shape, parts):
    """Coverage of each logo letter: fat round letters whose rows sway like the original's brush strokes."""
    for text, height, x, bottom, width in parts:
        out = np.zeros(shape)
        c = letters(text, "TitanOne-Regular", height, width)
        h, w = c.shape
        y0 = bottom - h
        for y in range(h):
            dx = x + round(1.4 * np.sin((y0 + y) / 7.0 + x / 23.0))
            out[y0 + y, dx:dx + w] = c[y]
        yield out


def ghostly(cover, pal, used, rows, y0=0):
    """Colour a coverage like the logo: white to lilac by row, a soft edge and a navy outline of 3 px."""
    body = cover > 0.35
    out = np.zeros(cover.shape, np.uint8)
    out[grow(body, 1) | grow(body, 3, False)] = NAVY
    y, x = np.nonzero(body)
    a = np.clip((cover[y, x] - 0.2) / 0.6, 0, 1)[:, None]
    mix = pal[rows[y + y0]] * a + pal[NAVY] * (1 - a)
    out[y, x] = nearest(mix, pal, used)
    return out


def meint():
    old = load("MEINT")
    px, pal = old.copy(), palette("MEINT")
    logo = old[:80, :176]
    used = set(np.unique(logo).tolist()) - {0}
    # the fill of each row is its most frequent colour that is no outline
    rows, last = np.zeros(80, int), 22
    bright = pal.astype(int).sum(1) > 480
    for y in range(80):
        n = np.bincount(logo[y][bright[logo[y]] & (logo[y] > 0)], minlength=256)
        last = int(np.argmax(n)) if n.max(initial=0) >= 4 else last
        rows[y] = last
    # J, then u n c t i o; the two wisps (the dakuten of the original) float over the u
    px[:80, :176] = 0
    for cover in goo((80, 176), [("J", 58, 3, 77, 26), ("u", 39, 31, 77, 29), ("n", 39, 61, 76, 27),
                                 ("c", 39, 90, 77, 23), ("t", 39, 112, 77, 20), ("i", 39, 134, 76, 11),
                                 ("o", 39, 146, 77, 28)]):
        letter = ghostly(cover, pal, used, rows)
        px[:80, :176][letter > 0] = letter[letter > 0]
    # the wisp tiles: only the two flames stay
    for x, y in [(176, 80), (208, 80), (176, 112), (208, 112), (184, 144), (184, 176), (184, 208), (216, 208)]:
        t = px[y:y + 32, x:x + 32]
        r, c = np.mgrid[:32, :t.shape[1]]
        t[(r > 26) | (c > 26) | (c < np.where(r < 16, 9, 7)) | (r > 22) & (c < 10)] = 0
    # the last n: the ghost rises from its right leg
    for x, y, dx, w in [(176, 0, 0, 56), (0, 160, 0, 56), (56, 160, 8, 64), (120, 160, 8, 64)]:
        cell = px[y:y + 80, x:x + w]
        ghost = cell.copy()
        c = np.zeros((80, w))
        n = letters("n", "TitanOne-Regular", 39, 40)
        n = np.asarray(Image.fromarray(n).resize((46, n.shape[0]), Image.BILINEAR))
        c[76 - n.shape[0]:76, dx + 3:dx + 49] = n
        body = c > 0.35
        cell[:] = ghostly(c, pal, used, rows)
        # the ghost down to its waist, without the thin tail of the old letter on its left; inside the n only its light
        # parts, so no outline cuts the two apart
        r, col = np.mgrid[:80, :w]
        if dx:
            left = np.where(r < 30, 28, 28 + (r - 30) * 14 // 26)
        else:
            left = np.where(r < 14, 30, np.where(r < 30, 25, 25 + (r - 30) * 11 // 26))
        light = pal.astype(int).sum(1)[ghost]
        on = (ghost > 0) & (r < 56) & (col >= left) & (body | (r < 46)) & ~(body & (r > 44) & (light < pal.astype(int).sum(1)[rows[r]] - 40))
        cell[on] = ghost[on]
    # the plate with the reading of HAUNTED
    px[83:93, 51:111] = 0
    return px


def fdai():
    old = load("FDAI")
    px, pal = old.copy(), palette("FDAI")
    bar, ink = 150, 8
    ys, xs = np.nonzero((px != 0) & (px != bar))
    px[ys, xs] = bar
    c = letters("Chase the Holy Student Council Badges!", "Anton-Regular", 13, 184, gap=0.5)
    c = place(px.shape, c, (200 - c.shape[1]) // 2, 5)
    on = c > 0.08
    a = np.clip(c[on] * 1.25, 0, 1)[:, None]
    used = set(np.unique(old).tolist()) - {0}
    px[on] = nearest(pal[ink] * a + pal[bar] * (1 - a), pal, used)
    return px


def tibg():
    left, right = load("TIBG1"), load("TIBG2")
    px, pal = np.concatenate([left, right], 1), palette("TIBG1")
    # the old line: white strokes and the black shadow 1 px right of and below them
    box = np.zeros_like(px, bool)
    box[215:229, 80:250] = True
    white = (pal.astype(int).min(1) > 225)[px] & box
    black = (pal.astype(int).max(1) < 40)[px] & box
    white[:, :84] &= box[:, :84]
    old = white | (grow(white) & black) | (grow(shift(white, 1, 1)) & black)
    teeth = (pal.astype(int).min(1) > 200)[px]
    new = fill(px[196:240, 60:270], grow(old, 1, False)[196:240, 60:270], pal, ~teeth[196:240, 60:270], reach=9)
    px[196:240, 60:270] = new
    c, top = pixels("©Nemu Mukudori/MediaWorks")
    m = place(px.shape, c, 80 + (170 - c.shape[1]) // 2, 217 + top) > 0
    lum = pal.astype(int).sum(1)
    px[grow(m)] = int(np.argmin(np.where(np.arange(256) > 0, lum, 9999)))
    px[m] = int(np.argmax(lum))
    return px[:, :240], px[:, 240:]


# ---- the badge message ----

def gradient(px, box, skip):
    """The most frequent index of each row of a cell, apart from the outline and shadow; gaps take the row above."""
    x, y, w, h = box
    out, last = [], None
    for r in range(y, y + h):
        n = np.bincount(px[r, x:x + w], minlength=16)
        n[list(skip)] = 0
        last = int(np.argmax(n)) if n.max() else last
        out.append(last)
    first = next(v for v in out if v is not None)
    return [first if v is None else v for v in out]


def cba():
    old = load("CBA")
    px = old.copy()
    green, purple, red, yellow, coral = 15, 14, 2, 13, 7
    # "Badge" stands before one badge ("Won!") and before six ("Guard!", so not "Guarded!")
    for box, word in [((64, 0, 96, 32), "Badge"), ((160, 0, 95, 32), "Guard!"), ((64, 32, 96, 32), "Won!")]:
        x, y, w, h = box
        rows = np.array(gradient(old, box, (0, green, purple)))
        c = letters(word, "Bangers-Regular", 24, w - 5, gap=1.5) > 0.5
        m = place((h, w), c.astype(float), (w - 2 - c.shape[1]) // 2, 3) > 0
        cell = np.zeros((h, w), np.uint8)
        edge = grow(m)
        cell[shift(edge, 2, 2) | shift(edge, 1, 1)] = purple
        cell[edge] = green
        yy, xx = np.nonzero(m)
        cell[yy, xx] = rows[yy]
        px[y:y + h, x:x + w] = cell
    # names: yellow with a coral outline, the 's too: in the purple and green of the old の it sank into the blue curtain
    px[32:64, 160:] = 0
    px[64:96, 32:] = 0
    px[96:] = 0
    for (x, y, w, h), lines in NAMES:
        cell = np.zeros((h, w), np.uint8)
        for k, parts in enumerate(lines):
            natural = letters("".join(parts), "LilitaOne-Regular", 13, gap=0.6).shape[1]
            c = letters("".join(parts), "LilitaOne-Regular", 13, w - 2, gap=0.6)
            m = place((h, w), c, 1, 3 + 18 * k) > 0.45
            end, start = "", 0
            for n, part in enumerate(parts):  # each part in its own colours
                end += part
                stop = w
                if n < len(parts) - 1:
                    stop = 1 + round((letters(end.rstrip(), "LilitaOne-Regular", 13, gap=0.6).shape[1] + 0.8)
                                     * c.shape[1] / natural)
                own = m.copy()
                own[:, :start] = own[:, stop:] = False
                ink, edge = {"Red": (red, coral), "Blue": (purple, coral)}.get(part.strip(), (yellow, coral))
                cell[grow(own, 1, False) & (cell == 0)] = edge
                cell[own] = ink
                start = stop
        px[y:y + h, x:x + w] = cell
    return px


NAMES = [  # cell in the texture, lines of parts
    ((160, 32, 95, 24), [("Nino-kun", "'s")]),
    ((32, 64, 116, 24), [("Kagamiko-chan", "'s")]),
    ((148, 64, 95, 24), [("Giant-kun", "'s")]),
    ((0, 96, 108, 24), [("Hanako-san", "'s")]),
    ((108, 96, 113, 24), [("Red ", "Mantle", "'s")]),
    ((0, 120, 104, 40), [("Blue ", "Hanten"), ("Nee-san", "'s")]),
    ((120, 128, 116, 24), [("The Chairman", "'s")]),
]


# ---- portraits, combo labels, the magazine ----

# old name's box in its 64x80 tile (x0, y0, x1), fill and outline index
FACES = [("Nino-kun", (14, 62, 63), 10, 8), ("Kagamiko", (18, 61, 53), 10, 8), ("Giant-kun", (14, 61, 63), 10, 8),
         ("Hanako", (18, 61, 54), 10, 8), ("Red Mantle", (3, 60, 64), 8, 10), ("Nee-san", (6, 60, 64), 10, 8),
         ("Kazumi", (16, 60, 56), 10, 8), ("Haruto", (16, 60, 58), 10, 8), ("Mutsuki", (17, 60, 52), 10, 8),
         ("Committee", (14, 59, 63), 10, 8), ("Yamiko", (15, 61, 63), 10, 8), ("Chairman", (13, 59, 64), 10, 9)]
FACE_COLOURS = 40.0  # how unlike two different indices are when the palette is not at hand


def kao():
    px = load("KAO")
    unlike = np.eye(16) * FACE_COLOURS
    for n, (name, (x0, y0, x1), ink, edge) in enumerate(FACES):
        tile = px[n // 4 * 80:n // 4 * 80 + 80, n % 4 * 64:n % 4 * 64 + 64]
        old = np.zeros(tile.shape, bool)
        old[y0:80, x0:x1] = np.isin(tile[y0:80, x0:x1], (ink, edge))
        old[:, :16] &= np.arange(80)[:, None] >= (72 if n < 4 else 64 if n < 8 else 71)
        old[62:80, 13:16] |= np.isin(tile[62:80, 13:16], (ink, edge)) & (x0 <= 14)
        src = np.zeros(tile.shape, bool)
        src[18:80] = True  # not from STAGE
        src[46:72, :17] = False  # nor from VS
        lines = [pixels(part, True, 3)[0] for part in (name.split(" ") if " " in name else [name])]
        new, y = np.zeros(tile.shape, bool), 79
        for c in reversed(lines):
            h, w = c.shape
            x = 16 + (47 - w) // 2 if w <= 47 else (64 - w) // 2
            y -= h
            new |= place(tile.shape, c, x, y) > 0
            y -= 1
        # a name that needs the whole width pushes VS up
        vs = np.zeros(tile.shape, bool)
        vs[46:72, :15] = (tile == 8)[46:72, :15] & ~old[46:72, :15]
        vs = (vs | grow(vs) & (tile == 14)) & ~old
        up = 0
        if (grow(new) & vs).any():
            up = np.nonzero(vs)[0].max() + 2 - np.nonzero(new)[0].min() + 1
            colours = np.where(vs, tile, 0)
            old |= vs
        tile[:] = fill(tile, old, unlike, src)
        if up:
            moved = shift(vs, 0, -up)
            tile[moved] = np.roll(colours, -up, 0)[moved]
        tile[grow(new)] = edge
        tile[new] = ink
    return px


def combo():
    px = load("COMBO")
    old = px.copy()
    px[0:16, 128:224] = 0
    for (x, y, w), word, src, edge in [((184, 0, 40), "Chain", 128, 14), ((208, 16, 40), "Cross", 160, 15),
                                       ((128, 0, 56), "Surround", 192, 14)]:
        rows = np.array(gradient(old, (src, 0, 32, 16), (0, edge)))
        c = letters(word, "LilitaOne-Regular", 11, w - 2, gap=0.4) > 0.45
        m = place((16, w), c.astype(float), (w - c.shape[1]) // 2, 2) > 0
        cell = np.zeros((16, w), np.uint8)
        cell[grow(m)] = edge
        yy, xx = np.nonzero(m)
        cell[yy, xx] = rows[yy]
        px[y:y + 16, x:x + w] = cell
    return px


def gao():
    old = load("GAO")
    px = np.zeros_like(old)
    white, blue, magenta, dark = 15, 2, 4, 3
    c, top = pixels("Monthly Dengeki Comic", True, 5)
    c = pixels("Monthly Dengeki Comic")[0] if c.shape[1] > 136 else c
    px[place(px.shape, c, 1, 2 + top) > 0] = white  # in line with the names above and below it
    # GAO!: the old fill row by row (its dither needs even and odd columns apart)
    even, odd = (gradient(old[:, k::2], (0, 17, 68, 47), (0, 1, blue, magenta, dark, 11)) for k in (0, 1))
    c = letters("GAO!", "TitanOne-Regular", 38, 126, gap=3)
    c = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize((124, 39), Image.BICUBIC)) > 127
    m = place(px.shape, c.astype(float), 2, 19) > 0
    edge = grow(m, 2, False)
    for k in (4, 3, 2, 1):
        px[shift(edge, k, k) & (px != white)] = dark if k == 4 else magenta
    px[edge] = blue
    yy, xx = np.nonzero(m)
    px[yy, xx] = np.where(xx % 2, np.array(odd)[yy - 17], np.array(even)[yy - 17])
    return px


# ---- commands ----

DRAW = {"MEINT": meint, "FDAI": fdai, "TIBG": tibg, "CBA": cba, "GAO": gao, "KAO": kao, "COMBO": combo}


def draw(job):
    new = DRAW[job]()
    return {"TIBG1": new[0], "TIBG2": new[1]} if job == "TIBG" else {job: new}


def make(names):
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        done = {k: v for d in pool.map(draw, names or DRAW) for k, v in d.items()}
    for name, new in done.items():
        old = load(name)
        a = np.zeros((*old.shape, 2), np.uint8)
        diff = old != new
        a[diff] = np.stack([new[diff], np.full(diff.sum(), 255)], 1)
        Image.fromarray(a, "LA").save(OUT / f"{name}.png", optimize=True)
        print(f"{name}: {diff.sum()} of {old.size} pixels changed")


def view(out):
    Path(out).mkdir(parents=True, exist_ok=True)
    for name in TEXTURES:
        old, pal = load(name), palette(name)
        mask, new = edit(name)
        now = np.where(mask, new, old)
        both = []
        for a in (old, now):
            rgb = pal[a]
            if not name.startswith(("TIBG", "KAO")):
                rgb = np.where((a == 0)[..., None], np.uint8([70, 90, 70]), rgb)
            both.append(rgb.astype(np.uint8))
        im = np.concatenate(both, 0 if old.shape[1] > 1.5 * old.shape[0] else 1)
        z = max(1, min(6, 1500 // im.shape[1]))
        Image.fromarray(im).resize((im.shape[1] * z, im.shape[0] * z), Image.NEAREST).save(Path(out) / f"{name}.png")


# what each texture may change: the boxes of the survey's rows (x, y, w, h)
AREAS = {
    "MEINT": [(0, 0, 232, 80), (51, 83, 60, 10), (176, 80, 72, 160), (0, 160, 184, 80)],
    "FDAI": [(0, 0, 200, 24)],
    "TIBG1": [(76, 212, 164, 20)], "TIBG2": [(0, 212, 16, 20)],
    "CBA": [(64, 0, 192, 64), (32, 64, 224, 96), (0, 96, 256, 64)],
    "GAO": [(0, 0, 136, 64)],
    "KAO": [(x, y + 46, 64, 34) for y in (0, 80, 160) for x in (0, 64, 128, 192)],
    "COMBO": [(128, 0, 96, 16), (208, 16, 48, 16)],
}


def check():
    bad = []
    for name, areas in AREAS.items():
        if not (OUT / f"{name}.png").exists():
            bad.append(f"{name}: not redrawn")
            continue
        mask, new = edit(name)
        old = load(name)
        if mask.shape != old.shape:
            bad.append(f"{name}: wrong size")
            continue
        outside = mask.copy()
        for x, y, w, h in areas:
            outside[y:y + h, x:x + w] = False
            if not mask[y:y + h, x:x + w].any():
                bad.append(f"{name}: nothing redrawn in {x},{y} {w}x{h}")
        if outside.any():
            y, x = np.argwhere(outside)[0]
            bad.append(f"{name}: {outside.sum()} pixels changed outside the text, first {x},{y}")
        if new[mask].max(initial=0) >= (256 if str(TEXTURES[name][0]).startswith("CNFG") else 16):
            bad.append(f"{name}: an index past its palette")
    for b in bad:
        print(b)
    print(f"{len(AREAS)} textures, {len(bad)} errors")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("make", "view", "check"))
    ap.add_argument("args", nargs="*", help="make: which pictures (" + " ".join(DRAW) + "); view: the output folder")
    a = ap.parse_args()
    if a.cmd == "make":
        make(a.args)
    elif a.cmd == "view":
        view(a.args[0] if a.args else ROOT / "work/qa/gfx")
    else:
        return check()
    return 0


if __name__ == "__main__":
    sys.exit(main())
