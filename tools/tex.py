""".TEX textures: 16-byte header (u32 width, 0, height, 0), then raw 4bpp (low nibble first) or 8bpp pixels.
The palettes are not in the file (docs/re/graphics.md).

usage: python -X utf8 tools/tex.py info [DIR]            list every texture
       python -X utf8 tools/tex.py png OUTDIR FILE..     render in index greys (4bpp: index*17)
       python -X utf8 tools/tex.py sheet OUT.png FILE.. [--width 1500] [--zoom 1]
"""
import argparse
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
TREE = ROOT / "work/disc/tree"


EXE_BASE = 0x8000F800  # RAM address of EXE file offset 0


def exe_textures(exe):
    """Texture headers compiled into the EXE: (file offset, width, height). The bpp is not stored."""
    for off in range(0x800, len(exe) - 16, 4):
        w, z0, h, z1 = struct.unpack_from("<4I", exe, off)
        if not z0 and not z1 and 8 <= w <= 256 and 8 <= h <= 256 and w % 4 == 0:
            yield off, w, h


def load(path):
    """-> (width, height, bpp, bytes with one index per pixel)."""
    d = Path(path).read_bytes()
    w, z0, h, z1 = struct.unpack_from("<4I", d)
    body = d[16:]
    if z0 or z1:
        raise ValueError(f"{path}: not a TEX header")
    if len(body) == w * h:
        return w, h, 8, body
    if len(body) == w * h // 2:
        px = bytearray(w * h)
        px[0::2] = bytes(b & 15 for b in body)
        px[1::2] = bytes(b >> 4 for b in body)
        return w, h, 4, bytes(px)
    raise ValueError(f"{path}: {len(body)} bytes do not fit {w}x{h}")


def save(path, w, h, bpp, px):
    if bpp == 4:
        px = bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
    Path(path).write_bytes(struct.pack("<4I", w, 0, h, 0) + bytes(px))


def image(path):
    w, h, bpp, px = load(path)
    im = Image.frombytes("L", (w, h), px)
    return im.point(lambda v: v * 17) if bpp == 4 else im


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("info")
    p.add_argument("dir", nargs="?", default=str(TREE))
    p = sub.add_parser("png")
    p.add_argument("out")
    p.add_argument("files", nargs="+")
    p = sub.add_parser("exe")
    p.add_argument("out")
    p = sub.add_parser("sheet")
    p.add_argument("out")
    p.add_argument("files", nargs="+")
    p.add_argument("--width", type=int, default=1500)
    p.add_argument("--zoom", type=int, default=1)
    a = ap.parse_args()
    if a.cmd == "exe":
        exe = (TREE / "SLPS_006.68").read_bytes()
        Path(a.out).mkdir(parents=True, exist_ok=True)
        for off, w, h in exe_textures(exe):
            for bpp in (4, 8):
                body = exe[off:off + 16 + w * h * bpp // 8]
                (Path(a.out) / f"{off + EXE_BASE:08x}_{bpp}.TEX").write_bytes(body)
            print(f"{off:x} {off + EXE_BASE:08x} {w}x{h}")
    elif a.cmd == "info":
        for f in sorted(Path(a.dir).rglob("*.TEX")):
            w, h, bpp, _ = load(f)
            print(f"{f.parent.name}/{f.name}\t{w}x{h}\t{bpp}bpp")
    elif a.cmd == "png":
        Path(a.out).mkdir(parents=True, exist_ok=True)
        for f in map(Path, a.files):
            image(f).save(Path(a.out) / f"{f.parent.name}_{f.stem}.png")
    else:
        place, x, y, rowh = [], 0, 0, 0
        for f in map(Path, a.files):
            im = image(f)
            im = im.resize((im.width * a.zoom, im.height * a.zoom), Image.NEAREST)
            if x and x + im.width > a.width:
                x, y, rowh = 0, y + rowh + 16, 0
            place.append((x, y, im, f"{f.parent.name}/{f.stem}"))
            x, rowh = x + im.width + 6, max(rowh, im.height)
        sheet = Image.new("RGB", (max(x + i.width for x, _, i, _ in place), y + rowh + 14), (40, 0, 80))
        d = ImageDraw.Draw(sheet)
        for x, y, im, name in place:
            d.text((x, y), name, fill=(255, 255, 0))
            sheet.paste(im, (x, y + 13))
        sheet.save(a.out)
        print(a.out, sheet.size)


if __name__ == "__main__":
    main()
