"""Message pages: the EXE's lists that copy .KNJ lines into the on-screen text strip (F_80039E84 / F_80039F0C).

A page is 4-byte records {file, first line, line count, destination line}, ended by a file byte of 0xFF:
  file < 0x59  index into the .KNJ table at 800794B8; copies `count` 256x15 lines to the strip at 16*dest
  file FD, FC  draws one glyph over a cell, 遥 (8007961C) or a heart (8007963C): line byte unused, count = column, dest = row
  file FE      clears `count` lines from `dest`
usage: python -X utf8 tools/pages.py              every page with its text
       python -X utf8 tools/pages.py --coverage   non-blank .KNJ lines no page shows; exit 1 if any
"""
import argparse
import collections
import functools
import struct
from pathlib import Path

import numpy as np

import krom

ROOT = Path(__file__).resolve().parent.parent
TREE = ROOT / "work/disc/tree"
BASE = 0x8000F800
KNJ_TABLE, KNJS = 0x800794B8, 89
DATA_LO, DATA_HI = 0x80062000, 0x80088000
# .KNJ files compiled into the EXE (table value 1), index -> name; matched on content by tools/recon_check.py
EMBEDDED = {11: "HARU06", 12: "HARU07", 13: "HARU08", 14: "HARU09", 24: "MUTS07", 26: "MUTS09", 27: "MUTS0A",
            39: "KAZU09", 43: "KAZU0D", 44: "KAZU0E", 45: "KAZU0F", 50: "OPPR01", 51: "OPPR02", 52: "OPPR03",
            56: "OPPR07", 57: "OPPR08", 58: "OPPR09", 62: "OPPR0D", 63: "OPPR0E", 64: "OPPR0F"}


@functools.cache
def exe():
    return (TREE / "SLPS_006.68").read_bytes()


@functools.cache
def files():
    """index -> (name, path or None, decoded lines)."""
    by_name = {p.stem: p for p in TREE.glob("MSG*/*.KNJ") if p.parent.name != "MSG3" or not p.stem.startswith("ASDM")}
    out = {}
    for i in range(KNJS):
        p = struct.unpack_from("<I", exe(), KNJ_TABLE - BASE + i * 4)[0]
        if p == 1:
            name = EMBEDDED[i]
        else:
            o = p - BASE
            name = exe()[o:exe().index(b"\0", o)].decode().split("\\")[-1].split(".")[0]
        path = by_name.get(name)
        out[i] = (name, path, [t.rstrip("　") for t, _ in krom.lines(path.read_bytes())] if path else [])
    return out


def page(a):
    """[(file, line, count, dest)] of the page at a, or None."""
    e, o, out = exe(), a - BASE, []
    while e[o] != 0xFF:
        f, line, n, dest = e[o:o + 4]
        if f < KNJS:
            if not 1 <= n <= 16 or line + n > len(files()[f][2]) or dest > 15:
                return None
        elif f in (0xFC, 0xFD, 0xFE):
            if n > 16 or dest > 15:
                return None
        else:
            return None
        out.append((f, line, n, dest))
        o += 4
        if len(out) > 40:
            return None
    return out


@functools.cache
def refs():
    """Data addresses something in the original EXE points at -> where."""
    return find_refs(exe(), DATA_LO, DATA_HI)


def find_refs(e, data_lo, data_hi):
    """Addresses in data_lo..data_hi that something in the EXE image e points at -> [where]: pointer words, and
    lui+addiu or lui+load pairs in its code."""
    out = collections.defaultdict(list)
    words = np.frombuffer(e, "<u4", len(e) // 4 - 0x200, 0x800)
    for i in np.flatnonzero((words >= data_lo) & (words < data_hi) | (words >> 26 == 0x0F)).tolist():
        o, w = 0x800 + 4 * i, int(words[i])
        if data_lo <= w < data_hi:
            out[w].append(o + BASE)
        if w >> 26 == 0x0F:  # lui rt, hi
            rt, hi = w >> 16 & 31, w << 16 & 0xFFFFFFFF
            for k in range(1, 13):
                if o + 4 * k + 4 > len(e):
                    break
                x = struct.unpack_from("<I", e, o + 4 * k)[0]
                if x >> 26 in (0x09, 0x20, 0x21, 0x23, 0x24, 0x25) and x >> 21 & 31 == rt:  # addiu/load _, lo(rt)
                    lo = x & 0xFFFF
                    va = hi + (lo - 0x10000 if lo & 0x8000 else lo) & 0xFFFFFFFF
                    if data_lo <= va < data_hi:
                        out[va].append(o + 4 * k + BASE)
                        if x >> 26 == 0x09:  # then addiu _, that register, small offset
                            for j in range(o + 4 * k + 4, min(o + 4 * k + 44, len(e) - 3), 4):
                                y = struct.unpack_from("<I", e, j)[0]
                                d = y & 0xFFFF
                                d -= (d & 0x8000) << 1
                                if y >> 26 == 0x09 and y >> 21 & 31 == x >> 16 & 31 and 0 < abs(d) <= 64:
                                    out[va + d].append(j + BASE)
                    break
    return out


def pages():
    """(address, records) of every referenced page that shows text. F_80038CEC's pages start one byte into a struct."""
    done = set()
    for r in sorted(refs()):
        for a in (r, r + 1):
            p = page(a) if a not in done else None
            if p and any(f < KNJS for f, *_ in p) and plausible(p):
                done.add(a)
                yield a, p
                break


def plausible(p):
    """Drop chance matches: text must be non-blank and destinations must not overlap."""
    used = set()
    for f, line, n, dest in p:
        if f < KNJS:
            if not any(files()[f][2][line:line + n]):
                return False
            for k in range(dest, dest + n):
                if k in used:
                    return False
                used.add(k)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--coverage", action="store_true")
    a = ap.parse_args()
    seen = collections.Counter()
    ps = list(pages())
    for addr, p in ps:
        if not a.coverage:
            print(f"{addr:08x} " + " ".join(f"{f:02x},{l},{n},{d}" for f, l, n, d in p))
        for f, line, n, dest in p:
            if f >= KNJS:
                continue
            for k in range(n):
                seen[f, line + k] += 1
                if not a.coverage:
                    print(f"    {dest + k:2d} {files()[f][0]}:{line + k:<2d} {files()[f][2][line + k]}")
    miss = [(f, k) for f, (_, _, ls) in files().items() for k, t in enumerate(ls) if t and not seen[f, k]]
    total = sum(1 for _, _, ls in files().values() for t in ls if t)
    print(f"{len(ps)} pages, {total - len(miss)} of {total} non-blank lines shown")
    for f, k in miss:
        print(f"  never shown: {files()[f][0]}:{k} {files()[f][2][k]}")
    return 1 if a.coverage and miss else 0


if __name__ == "__main__":
    raise SystemExit(main())
