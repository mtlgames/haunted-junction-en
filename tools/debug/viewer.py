"""String viewer: show any message page or menu word of the disc in the game's own box, by id, from a cold boot.

usage: python -X utf8 tools/debug/viewer.py 8007A20C w115 ..   pages by address (tools/pages.py lists them), words by
                                                               number (wN, 0-129); shots in work/qa/viewer/
       python -X utf8 tools/debug/viewer.py --all              every page and word; exit 1 when one does not show right
       --rom CUE (default: the original disc)  --jobs N  --no-check
A page of more than three lines gives one shot for each box: page_<address>_<box>.png. Words are packed onto screens,
words_<n>.png; the list printed says where each one is. Pages: every line's full bitmap must be in the shot of its box.
Words: every letter must change its 16x16 cell against the empty screen.
An English build (build.py leaves <name>.json beside it): shots go to work/qa/viewer_<name>/, lines are checked by
tools/debug/drawn.py, and --all shows the pages only, because most menu text is no longer made of words.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import pages  # noqa: E402
import spawn  # noqa: E402
import story  # noqa: E402
import textproof  # noqa: E402  (tools/debug, this script's folder)
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_pool  # noqa: E402

ROM = "rom/Haunted Junction - Seitokai Badge o Oe! (Japan).cue"
OUT = ROOT / "work/qa/viewer"
BOX = 3                       # lines in a box
ON_SCREEN = 15                # cells right of the box's x 80 (one line, in the opening, has 16)
MAX_SLOT, MAX_WORDS = 110, 27  # sprite slots and list records the how-to menu leaves for words
TOP, BOTTOM, LEFT, RIGHT, STEP = 40, 208, 32, 316, 24


def original(recs):
    """{row: cells to type} of a page on the original disc."""
    return {r: max(1, min(16, len(t))) for r, (t, _) in textproof.page_rows(recs).items()}


def script(rows):
    """The typing script that shows a page box by box: line lengths, FE after each line, F8 F7 = pause and clear."""
    out = []
    for r in range(max(rows) // BOX * BOX + BOX):
        out += [rows.get(r, 1), 0xFE]
        if r % BOX == BOX - 1:
            out += [0xF8, 0xF7]
    return bytes(out + [0xFF])


def screens(ids):
    """Pack words onto screens: [[(word, x, y, slot)]]."""
    out, cur, x, y, slot = [], [], LEFT, TOP, 2
    for w in ids:
        n = len(spawn.words()[w][1])
        if x > LEFT and x + 16 * n > RIGHT:
            x, y = LEFT, y + STEP
        if y > BOTTOM or slot + n > MAX_SLOT or len(cur) == MAX_WORDS:
            out.append(cur)
            cur, x, y, slot = [], LEFT, TOP, 2
        cur.append((w, x, y, slot))
        x, slot = x + 16 * (n + 1), slot + n
    return out + [cur] if cur else out


def emulate(job):
    name, rom, args, frames = job
    d = OUT / name
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), rom, "--out", str(d),
                        "--script", "tools/debug/warp.lua", "--script", "tools/debug/viewer.lua", "--var", "STAY=1",
                        *args, "--frames", str(frames)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.returncode


def check_page(item):
    """The lines of a page that are not in the shot of their box."""
    addr, recs = item
    bad = []
    rows = textproof.page_rows(recs)
    for box in range(max(rows) // BOX + 1):
        shot = OUT / f"page_{addr:08X}_{box + 1}.png"
        im = textproof.bright(shot) if shot.exists() else None
        for r in range(box * BOX, box * BOX + BOX):
            if r not in rows or not rows[r][0].strip("　"):
                continue
            text, cells = rows[r]
            lead = len(text) - len(text.lstrip("　"))
            bits = textproof.bitmap(cells[lead:min(len(text), ON_SCREEN)])
            if im is None or not textproof.find(im, textproof.lit_first(bits), bits):
                bad.append(f"{addr:08X} box {box + 1} line {r}: {text}")
    return bad


def check_words(layout):
    bad = []
    def shot(k):
        p = OUT / f"words_{k:02d}.png"
        return np.asarray(Image.open(p).convert("RGB")).astype(int) if p.exists() else None
    empty = shot(len(layout) + 1)
    for k, words in enumerate(layout, 1):
        im = shot(k)
        for w, x, y, _ in words:
            ids = spawn.words()[w][1]
            for i, a in enumerate(ids):
                cell = np.s_[y:y + 16, x + 16 * i:x + 16 * i + 16]
                if a and (im is None or empty is None or (abs(im[cell] - empty[cell]).max(axis=2) > 40).sum() < 6):
                    bad.append(f"word {w} letter {i} on screen {k}: {spawn.word_text(ids)}")
                    break
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--rom", default=ROM)
    ap.add_argument("--jobs", type=int, default=max(1, min(10, (os.cpu_count() or 2) // 2)))
    ap.add_argument("--no-check", action="store_true")
    a = ap.parse_args()
    global OUT
    known = dict(pages.pages())
    drawn = (ROOT / a.rom).with_suffix(".json")
    english = {}
    if drawn.exists():
        OUT = OUT.with_name(f"viewer_{drawn.stem}")
        english = {int(i, 16): {r: story.cells(t) for r, t in enumerate(rows)}
                   for i, rows in json.loads(drawn.read_text(encoding="utf-8"))["pages"].items()}
    if a.all and english:
        want, words = list(english), []
    elif a.all:
        want, words = list(known), [w for w, (p, ids) in enumerate(spawn.words()) if p and any(ids)]
    else:
        words = [int(i[1:]) for i in a.ids if re.fullmatch(r"w\d+", i)]
        want = [int(i, 16) for i in a.ids if not i.startswith("w")]
        for p in want:
            known.setdefault(p, pages.page(p))
        wrong = [f"{p:08X}" for p in want if not known[p]] + [f"w{w}" for w in words if not spawn.words()[w][1]]
        if wrong or not want + words:
            ap.error("not a page or word: " + " ".join(wrong) if wrong else "give ids or --all")
    shutil.rmtree(OUT, ignore_errors=True)  # only this script writes there
    OUT.mkdir(parents=True)

    jobs = {}
    typing = {p: script(english.get(p) or original(known[p])) for p in want}
    size = {p: len(s) for p, s in typing.items()}
    n = min(a.jobs - bool(words), len(want)) or 1
    blocks = [[] for _ in range(n)]
    for p in sorted(want, key=lambda p: -size[p]):  # longest first, each to the shortest block
        min(blocks, key=lambda b: sum(size[q] + 20 for q in b)).append(p)
    for i, b in enumerate(b for b in blocks if b):
        f = OUT / f"pages_{i}.txt"
        f.write_text("".join(f"{p:08X} {typing[p].hex()}\n" for p in b), encoding="utf-8", newline="\n")
        jobs[f"pages_{i}"] = (f"pages_{i}", a.rom, ["--var", "SCENE='viewer'", "--var", f"PAGES='{f.as_posix()}'"],
                              3000 + 400 * sum(size[p] // 8 + 1 for p in b))
    layout = screens(words)
    if words:
        f = OUT / "screens.txt"
        f.write_text("".join(" ".join(",".join(map(str, w)) for w in s) + "\n" for s in layout), encoding="utf-8",
                     newline="\n")
        jobs["words"] = ("words", a.rom, ["--var", "SCENE='howto_menu'", "--var", f"SCREENS='{f.as_posix()}'"],
                         5000 + 400 * len(layout))
    result = run_pool(list(jobs), lambda name: emulate(jobs[name]), workers=a.jobs, cost=lambda name: jobs[name][3])
    failed = [f"{k}: {v}" for k, v in result.items() if v != "ok"]
    for name in jobs:  # one folder of shots, whatever block showed them
        for p in [*(OUT / name).glob("page_*.png"), *(OUT / name).glob("words_*.png")]:
            p.replace(OUT / p.name)
    if not a.all:
        for k, s in enumerate(layout, 1):
            for w, x, y, _ in s:
                print(f"words_{k:02d}.png x {x} y {y}: w{w} {spawn.word_text(spawn.words()[w][1])}")
    bad = []
    if not a.no_check and not english:
        with ProcessPoolExecutor(min(6, len(want) // 8 + 1)) as ex:
            bad = [b for bs in ex.map(check_page, [(p, known[p]) for p in want], chunksize=4) for b in bs]
        bad += check_words(layout)
    shots = len(list(OUT.glob("page_*.png"))), len(list(OUT.glob("words_*.png")))
    print(f"viewer: {len(want)} pages in {shots[0]} boxes, {len(words)} words on {shots[1]} screens, "
          f"{len(bad)} not shown right{' (check them with drawn.py)' if english else ' (not checked)' if a.no_check else ''}")
    for b in failed + bad:
        print("MISS", b)
    return 1 if failed or bad else 0


if __name__ == "__main__":
    sys.exit(main())
