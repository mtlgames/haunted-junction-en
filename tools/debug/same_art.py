"""Did an English build damage the pictures? Compares each scene's shot with the original disc's, text left out.

usage: python -X utf8 tools/debug/same_art.py [work/states/marker] [--most 0.12]
Needs the shots of tools/debug/check_debug.py for both discs. Prints the share of pixels that differ outside white, dark
and blue text pixels, largest first; scenes over --most are listed as LOOK (exit 1). Moving pictures differ by themselves
(matches, demos): look at both shots with the skill's sheet.py --compare and rule them in KNOWN.
"""
import argparse
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = ROOT / "work/states/scenes"
KNOWN = ("match_", "versus_match", "versus_win", "howto_demo", "opening_",  # play, demos and scrolling text
         "ending_after_3_",  # the portrait still slides in when the first, shorter English box is typed
         "credits_21")       # the magazine's redrawn logo


def text(im):
    """Pixels that may be text or its outline, grown by one pixel."""
    lo, hi, blue = im.min(axis=2), im.max(axis=2), im[..., 2] > im[..., 0] + 40
    t = np.pad((lo > 190) | (hi < 60) | blue, 1)
    return (t[1:-1, 1:-1] | t[:-2, 1:-1] | t[2:, 1:-1] | t[1:-1, :-2] | t[1:-1, 2:])


def share(job):
    a, b = (np.asarray(Image.open(p).convert("RGB")).astype(int) for p in job)
    if a.shape != b.shape:
        return 1.0
    keep = ~(text(a) | text(b))
    return float((abs(a - b).max(axis=2)[keep] > 48).mean()) if keep.any() else 0.0


def tour_pairs(folder):
    """({scene: (original's shot, English shot)}, scenes the original has no shot of) from two tours."""
    def shot(d):
        boxes = re.findall(r"^BOX (\w+) frame", (d / "log.txt").read_text(encoding="utf-8"), re.M)
        return d / (f"box_{boxes[0]}.png" if boxes else "final.png")
    names = [ln.split("\t")[0] for ln in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
             if ln and not ln.startswith("#")]
    dirs = {n: (ROOT / "work/qa/run/jp" / n, folder / n) for n in names if (folder / n / "log.txt").exists()}
    lost = [n for n, (jp, _) in dirs.items() if not (jp / "log.txt").exists()]
    return {n: (shot(jp), shot(en)) for n, (jp, en) in dirs.items() if n not in lost}, lost


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shots", nargs="?", default="work/states/marker")
    ap.add_argument("--most", type=float, default=0.12)
    ap.add_argument("--tour", action="store_true", help="shots is a run folder of tools/tour.py; compare it with "
                    "work/qa/run/jp: the last shot of a single screen, the first box of a dialogue")
    a = ap.parse_args()
    if a.tour:
        pairs, lost = tour_pairs(ROOT / a.shots)
    else:
        names = sorted(p.stem for p in (ROOT / a.shots).glob("*.png"))
        lost = [n for n in names if not (ORIGINAL / f"{n}.png").exists()]
        pairs = {n: (ORIGINAL / f"{n}.png", ROOT / a.shots / f"{n}.png") for n in names if n not in lost}
    with ProcessPoolExecutor(8) as ex:
        got = dict(zip(pairs, ex.map(share, pairs.values(), chunksize=8)))
    bad = [n for n in sorted(got, key=lambda n: -got[n]) if got[n] > a.most]
    look = [n for n in bad if not n.startswith(KNOWN)]
    print(f"same_art: {len(got)} scenes, {len(bad)} differ by more than {a.most:.0%}, {len(look)} of them not known to move; "
          f"no original shot: {lost or 'none'}")
    for n in bad:
        print("LOOK " if n in look else "moves", f"{got[n]:.0%}", n)
    return 1 if look or lost or not got else 0


if __name__ == "__main__":
    sys.exit(main())
