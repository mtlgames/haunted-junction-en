"""List the textured GPU packets of a frame by walking the ordering tables in a 2 MB RAM dump.

usage: python -X utf8 tools/prims.py RAM.bin [--tpage HEX] [--clut HEX]
Prints: packet address, op, screen x,y, u,v, w,h, tpage (VRAM x,y), clut (x,y).
Get the dump with:  play.py/emu.py ... --script tools/lua/dumpram.lua --var DUMPAT=<frame>
"""
import argparse
import collections
import struct


def walk(ram):
    """Yield each linked packet once: every word that is a tag (len<<24 | next) chained from the longest list."""
    n = len(ram) // 4
    w = struct.unpack(f"<{n}I", ram)
    pointed = collections.Counter()
    tags = {}
    for i in range(0x40000 // 4, n):
        t = w[i]
        ln, nx = t >> 24, (t & 0xFFFFFF)
        if ln <= 16 and nx != 0 and (nx == 0xFFFFFF or (nx % 4 == 0 and 0x10000 <= nx < 0x200000)):
            if ln == 0 or 0x20 <= (w[i + 1] >> 24) <= 0x7F or (w[i + 1] >> 24) >= 0xE1:
                tags[i * 4] = (ln, nx)
                if nx != 0xFFFFFF:
                    pointed[nx] += 1
    return w, tags, pointed


def decode(w, a, ln):
    """Textured primitives in one packet."""
    i, end = a // 4 + 1, a // 4 + 1 + ln
    tp = None
    while i < end:
        op = w[i] >> 24
        if op == 0xE1:
            tp = w[i] & 0x1FF
            i += 1
        elif 0x64 <= op <= 0x7F and op & 4:
            size = {0: None, 1: (1, 1), 2: (8, 8), 3: (16, 16)}[op >> 3 & 3]
            x, y = w[i + 1] & 0xFFFF, w[i + 1] >> 16
            uv = w[i + 2]
            if size is None:
                size = (w[i + 3] & 0xFFFF, w[i + 3] >> 16)
                i += 1
            yield op, x, y, uv & 255, uv >> 8 & 255, *size, tp, uv >> 16
            i += 3
        elif 0x20 <= op <= 0x3F:
            quad, tex, gour = op & 8, op & 4, op & 16
            nv = 4 if quad else 3
            j, xs, ys, uvs = i, [], [], []
            for k in range(nv):
                if k == 0 or gour:
                    j += 1
                v = w[j]
                xs.append(v & 0xFFFF)
                ys.append(v >> 16)
                j += 1
                if tex:
                    uvs.append(w[j])
                    j += 1
            if tex:
                us = [q & 255 for q in uvs]
                vs = [q >> 8 & 255 for q in uvs]
                yield (op, xs[0], ys[0], us[0], vs[0], max(us) - min(us), max(vs) - min(vs),
                       uvs[1] >> 16 & 0x1FF, uvs[0] >> 16)
            i = j
        else:
            break


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ram")
    ap.add_argument("--tpage", type=lambda s: int(s, 16))
    ap.add_argument("--clut", type=lambda s: int(s, 16))
    a = ap.parse_args()
    w, tags, pointed = walk(open(a.ram, "rb").read())
    s16 = lambda v: v - 65536 if v > 32767 else v
    n = 0
    for addr, (ln, _) in sorted(tags.items()):
        if not ln or not pointed[addr]:
            continue
        for op, x, y, u, v, pw, ph, tp, cl in decode(w, addr, ln):
            if a.clut is not None and cl != a.clut or a.tpage is not None and tp != a.tpage:
                continue
            t = "-" if tp is None else f"{tp:03x}({(tp & 15) * 64},{(tp >> 4 & 1) * 256},{4 << (tp >> 7 & 3)}b)"
            print(f"{0x80000000 + addr:08x} op{op:02x} xy {s16(x)},{s16(y)} uv {u},{v} wh {pw},{ph} tp {t} "
                  f"clut {cl:04x}({(cl & 63) * 16},{cl >> 6})")
            n += 1
    print(n, "textured primitives")


if __name__ == "__main__":
    main()
