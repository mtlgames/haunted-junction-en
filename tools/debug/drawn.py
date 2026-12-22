"""Is every text of an English build on screen, whole? Compares shots with the pictures the build drew (no OCR).

usage: python -X utf8 tools/debug/drawn.py [build/marker.json] [--shots DIR ..] [--where OUT.tsv]
Reads the list the build leaves beside its image (build/<name>.json: every dialogue line, every menu phrase with its
place) and the shots of tools/debug/check_debug.py and viewer.py for that build. A dialogue line may be anywhere in a
shot; a menu phrase must be at its own x and y, its strokes lighter than its outline. Exit 1 lists what no shot shows.
--where writes "id<TAB>shot" for every text found. "Continues left" (w103) has the menu font's letters: not covered.
"""
import argparse
import functools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import font  # noqa: E402
import textproof  # noqa: E402  (tools/debug, this script's folder)

SCREEN_W = 320
SAFE_W = 240      # the viewer's box starts at x 80
DARK = 60         # brightest channel of an outline pixel
FRAMED = 10      # rows of the first portrait's name above the 1P cursor's frame, which starts there in every shot


@functools.cache
def line(text, most=SAFE_W):
    b = font.bits(text, 256)[:, :most]
    x0, x1 = np.flatnonzero(b.any(0))[[0, -1]]
    b = np.pad(b[:, max(0, x0 - 1):x1 + 2], ((0, 0), (0, 1)))
    lit = np.argwhere(b)
    np.random.default_rng(1).shuffle(lit)  # scattered points reject a wrong place soonest
    return lit[:60], b, np.argwhere(b), np.argwhere(font.outline(b))


def text_parts(rgb):
    """(pixels bright enough for the white strokes, pixels dark enough for their outline)"""
    return rgb.min(axis=2) >= textproof.BRIGHT, rgb.max(axis=2) < DARK


def has_line(parts, text, most=SAFE_W):
    """Every stroke and its dark outline somewhere in the shot, whatever is behind."""
    lit, b, strokes, edge = line(text, most)
    white, dark = (np.pad(p, ((0, 0), (0, 2)), constant_values=False) for p in parts)
    h, w = b.shape
    H, W = white.shape[0] - h + 1, white.shape[1] - w + 1
    ok = np.ones((H, W), bool)
    for i, (dy, dx) in enumerate(lit):
        ok &= white[dy:dy + H, dx:dx + W]
        if i % 6 == 5 and not ok.any():
            return False
    return any(white[y + strokes[:, 0], x + strokes[:, 1]].all() and dark[y + edge[:, 0], x + edge[:, 1]].mean() >= 0.97
               for y, x in np.argwhere(ok))


def has_phrase(rgb, text, bold, x, y, rows=16):
    pic = font.menu(text, bold)[:rows]
    pic = pic[:, :np.flatnonzero(pic.any(0))[-1] + 1]
    h, w = pic.shape
    if x < 0 or x + w > rgb.shape[1] or y + h > rgb.shape[0]:
        return False
    box = rgb[y:y + h, x:x + w].sum(axis=2).astype(int)
    edge, ink = box[pic == font.EDGE], box[(pic == font.FILL) | (pic == font.SHINE)]
    return edge.std() < 40 and (ink > edge.mean() + 60).mean() > 0.98


def cut_lines(job):
    """The rows of a page shown whole (profiles, credits) that its own scene's shot does not show to their last pixel."""
    shot, rows = job
    parts = text_parts(np.asarray(Image.open(shot).convert("RGB")))
    return [f"{shot.stem} row {k}: {t}" for k, t in enumerate(rows) if t.strip() and not has_line(parts, t, 256)]


def look(job):
    """The ids seen in one shot. A page counts line by line: "ID/row"."""
    shot, pages, menus = job
    im = np.asarray(Image.open(shot).convert("RGB"))
    if im.shape[1] != SCREEN_W:
        return shot, []
    seen = [i for i, (t, bold, x, y) in menus.items() if has_phrase(im, t, bold, x, y, FRAMED if i == "w021" else 16)]
    if pages:
        parts = text_parts(im)
        seen += [i for i, t in pages.items() if has_line(parts, t)]
    return shot, seen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("drawn", nargs="?", default="build/marker.json")
    ap.add_argument("--shots", nargs="+")
    ap.add_argument("--where")
    a = ap.parse_args()
    data = json.loads((ROOT / a.drawn).read_text(encoding="utf-8"))
    name = Path(a.drawn).stem
    folders = [ROOT / d for d in a.shots or (f"work/states/{name}", f"work/qa/viewer_{name}")]
    lines = {f"{p}/{r}": t for p, rows in data["pages"].items() for r, t in enumerate(rows) if t.strip()}
    jobs = []
    for shot in (s for d in folders for s in sorted(d.glob("*.png"))):
        if shot.stem.startswith("page_"):  # the viewer names the page
            page = shot.stem.split("_")[1]
            jobs.append((shot, {i: t for i, t in lines.items() if i.startswith(page)}, {}))
        else:
            jobs.append((shot, {}, data["menus"]))
    where = {}
    whole = [(folders[0] / f"{n}.png", data["pages"][f"{p:08X}"]) for n, p in textproof.expected().items()
             if n.startswith(("credits_", "profile_"))]
    with ProcessPoolExecutor(8) as ex:
        cut = [c for cs in ex.map(cut_lines, whole, chunksize=4) for c in cs]
        for shot, seen in ex.map(look, jobs, chunksize=8):
            for i in seen:
                where.setdefault(i, shot)
    missing = [i for i in [*lines, *data["menus"]] if i not in where]
    if a.where:
        (ROOT / a.where).write_text("".join(f"{i}\t{s.relative_to(ROOT).as_posix()}\n" for i, s in sorted(where.items())),
                                    encoding="utf-8", newline="\n")
    print(f"drawn: {len(jobs)} shots; {len(lines)} dialogue lines and {len(data['menus'])} menu phrases, {len(missing)} not seen")
    for i in missing:
        print("MISS", i, lines[i] if i in lines else data["menus"][i])
    print(f"drawn: {len(whole)} credits and profile pages in their own scenes, {len(cut)} lines cut")
    for c in cut:
        print("CUT", c)
    return 1 if missing or cut or not jobs or not whole else 0


if __name__ == "__main__":
    sys.exit(main())
