"""Which message pages are readable in screenshots of the ORIGINAL game: matches the .KNJ glyph bitmaps, no OCR.

usage: python -X utf8 tools/debug/textproof.py SHOT.png ..       the pages seen in each shot
       python -X utf8 tools/debug/textproof.py --scenes [DIR]    default work/states/scenes: every scene of scenes.tsv
                                                                 with a page must show that page; exit 1 listing misses
A line counts as seen where every lit pixel of its first five cells (or its next five) is bright in the shot and most
pixels between the strokes are not. Text is white over any picture, so only its own pixels are compared. The English build draws other
glyphs: this proves the warps and the viewer on the original disc only.
"""
import argparse
import functools
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import krom  # noqa: E402
import pages  # noqa: E402
import save  # noqa: E402  (tools/debug, this script's folder)

CELLS = 5        # leading cells of a line that must match; a page of shorter lines uses what it has, 2 at least
BRIGHT = 200     # darkest channel of a text pixel; a background pixel must stay under it
CLEAN = 0.80     # share of the pixels between the strokes that must not be bright
TSV = ROOT / "tools/debug/scenes.tsv"
KANA_DOTS = "　・"
STAMPS = {0xFD: 0x8007961C, 0xFC: 0x8007963C}  # page record -> glyph (遥 over the misspelt 晴, and a heart)


def page_rows(recs):
    """{strip row: [text, [16 cells of 30 bytes]]} a page draws, in the order the game runs its records."""
    out = {}
    for f, line, n, at in recs:
        if f < pages.KNJS:
            _, path, texts = pages.files()[f]
            data = path.read_bytes()
            for k in range(n):
                out[at + k] = [texts[line + k], [data[c * krom.CELL:(c + 1) * krom.CELL]
                                                 for c in range((line + k) * krom.COLS, (line + k + 1) * krom.COLS)]]
        elif f in STAMPS and at in out:  # one glyph of the EXE over a cell: row = at, column = n
            a = STAMPS[f] - pages.BASE
            out[at][1][n] = pages.exe()[a:a + krom.CELL]
        elif f == 0xFE:
            for k in range(n):
                out.pop(at + k, None)
    return out


def bitmap(cells):
    bits = np.unpackbits(np.frombuffer(b"".join(cells), np.uint8)).reshape(len(cells), 15, 16)
    return np.concatenate(list(bits), axis=1).astype(bool)


def lit_first(bits):
    """The lit pixels in a scattered order: spread points reject a wrong place soonest."""
    lit = np.argwhere(bits)
    np.random.default_rng(1).shuffle(lit)
    return lit


@functools.cache
def glyphs():
    """[(pages with this line, text, lit offsets, background mask)]: one entry for each distinct bitmap."""
    by_bits = {}
    for addr, recs in pages.pages():
        rows = []
        for t, cells in page_rows(recs).values():
            lead = len(t) - len(t.lstrip(KANA_DOTS))
            rows.append((t, cells, lead, len(t) - lead))
        most = max((r[3] for r in rows), default=0)
        need = max(2, min(CELLS, most))
        for t, cells, lead, size in rows:
            parts = [cells[lead:lead + need]] if size >= need else []
            if size >= 2 * CELLS:  # the start of a line can lie over a leader's bright hair
                parts.append(cells[lead + CELLS:lead + 2 * CELLS])
            dots = t.strip("　")
            if not dots.strip("・。") and len(dots) >= CELLS:  # a line of dots only: all of it
                a = len(t) - len(t.lstrip("　"))
                parts.append(cells[a:a + len(dots)])
            for p in parts:
                by_bits.setdefault(tuple(p), (t, []))[1].append(addr)
    out = []
    for cells, (t, addrs) in by_bits.items():
        bits = bitmap(cells)
        out.append((addrs, t, lit_first(bits), bits))
    return out


def find(im, lit, bits):
    """True where the bitmap is somewhere in the shot im (True = bright pixel)."""
    h, w = bits.shape
    H, W = im.shape[0] - h + 1, im.shape[1] - w + 1
    ok = np.ones((H, W), bool)
    for i, (dy, dx) in enumerate(lit[:24]):
        ok &= im[dy:dy + H, dx:dx + W]
        if i % 6 == 5 and not ok.any():
            return False
    for y, x in np.argwhere(ok):
        box = im[y:y + h, x:x + w]
        if box[bits].all() and (~box[~bits]).mean() >= CLEAN:
            return True
    return False


def bright(path):
    return np.asarray(Image.open(path).convert("RGB")).min(axis=2) >= BRIGHT


def seen(path):
    """{page: [line texts]} readable in the shot."""
    im = bright(path)
    found = {}
    if im.shape[0] >= 200 and im.shape[1] >= 256:
        for addrs, text, lit, bits in glyphs():
            if find(im, lit, bits):
                for a in addrs:
                    found.setdefault(a, []).append(text)
    return found


def shows(item):
    """True when the shot shows a line of the page."""
    path, page = item
    im = bright(path)
    return any(page in addrs and find(im, lit, bits) for addrs, _, lit, bits in glyphs())


def expected(tsv=TSV):
    """{scene: page address} from the comments mktsv.py writes: "page X", or "pair X" = the address of a pointer to it."""
    out = {}
    for ln in Path(tsv).read_text(encoding="utf-8").splitlines():
        m = re.match(r"(\w+)\t.*# (page|pair) ([0-9A-F]{8})", ln)
        if m:
            a = int(m[3], 16)
            out[m[1]] = pointer(a) if m[2] == "pair" else a
    return out


def pointer(a):
    return int.from_bytes(pages.exe()[a - pages.BASE:a - pages.BASE + 4], "little")


def scan(shots):
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 3)) as ex:
        return dict(zip((Path(p).stem for p in shots), ex.map(seen, shots, chunksize=4)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shots", nargs="*")
    ap.add_argument("--scenes", nargs="?", const=str(ROOT / "work/states/scenes"))
    ap.add_argument("--saves", help="the _sav folder of scene_states.py --sav-cases: each card of save.py must reach its talk")
    ap.add_argument("--tsv", default=str(TSV), help="the scene list, or a part of it")
    a = ap.parse_args()
    if a.saves:
        bad = 0
        for name in save.CASES:
            page = pointer(save.talk_pair(name))
            ok = shows((Path(a.saves) / name / "final.png", page))
            bad += not ok
            print(f"{name}: talk {page:08x} {'shown' if ok else 'NOT READABLE'}")
        return 1 if bad else 0
    if not a.scenes:
        for name, f in scan(a.shots).items():
            print(name, " ".join(f"{x:08x}({len(t)}) {t[0][:16]}" for x, t in sorted(f.items(), key=lambda i: -len(i[1]))[:3]))
        return 0
    want = expected(a.tsv)
    shot = {n: Path(a.scenes) / f"{n}.png" for n in want}
    with ProcessPoolExecutor(4) as ex:
        ok = dict(zip(want, ex.map(shows, [(shot[n], want[n]) for n in want], chunksize=8)))
    bad = [n for n in want if not ok[n]]
    print(f"{len(want) - len(bad)}/{len(want)} scenes show their page; "
          f"{len({p for n, p in want.items() if ok[n]})} different pages")
    got = scan([shot[n] for n in bad]) if bad else {}
    for n in bad:
        print(f"MISS {n}: page {want[n]:08x} not readable; seen: " + " ".join(f"{x:08x}" for x in list(got[n])[:4]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
