"""Phase-2 check: every scene of scenes.lua is reached from a cold boot and shows its page; edited saves load from the
title screen; the viewer shows every string.

usage: python -X utf8 tools/debug/check_debug.py                 all of it (about 4 minutes)
       python -X utf8 tools/debug/check_debug.py --only REGEX    only the scenes whose name matches, no viewer
       --rom CUE (default: the original disc)  --jobs N  --frames N
On the original disc the shots are compared with the glyph bitmaps (textproof.py); an English build has other glyphs, so
there only the warps themselves are checked. States and proof shots: work/states/scenes/.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

ROM = "rom/Haunted Junction - Seitokai Badge o Oe! (Japan).cue"
TSV = ROOT / "tools/debug/scenes.tsv"
OUT = "work/states/scenes"


def run(name, *cmd, keep=None):
    """Run a python script; print its verdict lines; True when it exits 0."""
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, cmd)], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    lines = (r.stdout + r.stderr).splitlines()
    for ln in lines if keep is None else [x for x in lines if re.search(keep, x)] or lines[-5:]:
        print(f"[{name}] {ln[:200]}", flush=True)
    print(f"[{name}] exit {r.returncode}", flush=True)
    return r.returncode == 0


def empty_tsv():
    """scene_states.py wants a scene list even when it only boots saves."""
    p = ROOT / "work/tmp/none.tsv"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("# no scenes\n", encoding="utf-8")
    return p


def route(path):
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    return ";".join(ln for ln in lines if ln and not ln.startswith("#"))


def saves(rom):
    """Edited cards, made from the one the save_done warp just wrote, load from the title screen."""
    ok = run("cards", "tools/debug/save.py", "--cases", "work/saves/cases")
    ok = ok and run("saves", Path(SKILL) / "scripts/scene_states.py", "regen", empty_tsv(), "--rom", rom, "--warp",
                    "tools/debug/warp.lua", "--out", "work/states/saves", "--jobs", "3", "--sav-cases",
                    "work/saves/cases/*.mcd", "--sav-route", route("tools/routes/load.txt"), "--sav-flag",
                    "80136B34=1A", keep=r"^MISS|\bok: ")
    if ok and rom == ROM:
        ok = run("talks", "tools/debug/textproof.py", "--saves", "work/states/saves/_sav")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only")
    ap.add_argument("--rom", default=ROM)
    ap.add_argument("--jobs", default="10")
    ap.add_argument("--frames", default="6500")
    ap.add_argument("--out", help="folder for states and shots (default: work/states/scenes, for another ROM "
                    "work/states/<its name>)")
    a = ap.parse_args()
    out = a.out or (OUT if a.rom == ROM else f"work/states/{Path(a.rom).stem}")
    ok = run("list", "tools/debug/mktsv.py", "--check")
    if not ok:
        return 1
    tsv = TSV
    if a.only:
        tsv = ROOT / "work/tmp/only.tsv"
        tsv.parent.mkdir(parents=True, exist_ok=True)
        rows = [ln for ln in TSV.read_text(encoding="utf-8").splitlines() if re.search(a.only, ln.split("\t")[0])]
        tsv.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    ok &= run("warps", Path(SKILL) / "scripts/scene_states.py", "regen", tsv, "--rom", a.rom, "--warp",
              "tools/debug/warp.lua", "--out", out, "--jobs", a.jobs, "--frames", a.frames, keep=r"^MISS|\bok: ")
    if a.rom == ROM:
        ok &= run("pages", "tools/debug/textproof.py", "--scenes", out, "--tsv", tsv)
    if not a.only:  # side by side, sharing the same number of emulators
        with ThreadPoolExecutor(2) as ex:
            saved, viewed = ex.submit(saves, a.rom), ex.submit(
                run, "viewer", "tools/debug/viewer.py", "--all", "--rom", a.rom, "--jobs", max(1, int(a.jobs) - 3),
                *([] if a.rom == ROM else ["--no-check"]))
            ok = saved.result() and viewed.result() and ok
    print("debug tool:", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
