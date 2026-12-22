"""Does the game's own flow show every line of its dialogue? Plays the opening and each talk, win, ending and demo to its end.

usage: python -X utf8 tools/debug/walk.py [--rom build/marker.cue] [--only REGEX] [--jobs N] [--check]
The viewer shows pages with scripts of its own; this runs the scripts the build rewrote (tools/story.py). A shot is taken
at the end of every box (walk.lua) into work/qa/walk_<rom>/<scene>/, then every line of every typed page in
build/<rom>.json must be readable in one of the shots of a scene that shows this page. --check: only look at the shots.
Text after "|" (Hanako's call, 80078D2C) belongs to one script of several and is looked for in all scenes.
"""
import argparse
import json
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
import drawn  # noqa: E402  (tools/debug, this script's folder)
import story  # noqa: E402
import textproof  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_pool  # noqa: E402

DEMO = "howto_demo_"  # these run through many pages, with play between the boxes
OPENING = "opening_"   # scrolling text: shots at fixed times


def play(name, rom, out):
    folder = out / name
    shutil.rmtree(folder, ignore_errors=True)  # only this script writes there
    demo = name.startswith(DEMO)
    idle = 2500 if name.startswith((DEMO, "ending_")) else 700  # some endings show pictures between their texts
    mode = "EVERY=80" if name.startswith(OPENING) else f"IDLE={idle}"
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), rom, "--out", str(folder),
                        "--script", "tools/debug/warp.lua", "--script", "tools/debug/walk.lua", "--var", f"SCENE='{name}'",
                        "--var", "STAY=1", "--var", mode, "--frames", "30000" if demo else "9000"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode


def look(job):
    """The numbers of the lines readable in a shot."""
    shot, lines = job
    parts = drawn.text_parts(np.asarray(Image.open(shot).convert("RGB")))
    return {k for k, t in lines.items() if drawn.has_line(parts, t, 256)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="build/marker.cue")
    ap.add_argument("--only", default=".")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = ROOT / "work/qa" / f"walk_{Path(a.rom).stem}"
    rows = json.loads((ROOT / a.rom).with_suffix(".json").read_text(encoding="utf-8"))["pages"]
    typed = {e["id"] for n in story.names() for e in story.load(n) if "boxes" in e}
    opening = {e["id"] for e in story.load("01_opening")}
    scenes = {n: f"{p:08X}" for n, p in textproof.expected().items() if f"{p:08X}" in typed | opening and re.search(a.only, n)}
    if not a.check:
        cost = {n: 9 if n.startswith(DEMO) else 1 for n in scenes}
        for n, r in run_pool(list(scenes), lambda n: play(n, a.rom, out), workers=a.jobs, cost=cost.get).items():
            if r != "ok":
                print(f"RUN {n}: {r}")

    demos = typed - {f"{p:08X}" for p in textproof.expected().values()}  # no scene is named for these: later pages
    shown = {n: {p} | (demos if n.startswith(DEMO) else opening if n.startswith(OPENING) else set())
             for n, p in scenes.items()}
    want = set().union(*shown.values())
    lines = {(p, k): t for p in want for k, t in enumerate(rows[p]) if t.strip()}
    jobs = []
    for n, ps in shown.items():
        mine = {k: t for k, t in lines.items() if k[0] in ps}
        jobs += [(s, mine) for s in sorted((out / n).glob("box_*.png"))]
    seen = set()
    with ProcessPoolExecutor(8) as ex:
        for found in ex.map(look, jobs, chunksize=8):
            seen |= found
    missing = sorted(set(lines) - seen)
    print(f"walk: {len(scenes)} scenes, {len(jobs)} boxes, {len(want)} pages, {len(lines)} lines, {len(missing)} not seen")
    for p, k in missing:
        print("MISS", p, k, rows[p][k], [n for n, q in scenes.items() if q == p][:3])
    return 1 if missing or not jobs else 0


if __name__ == "__main__":
    sys.exit(main())
