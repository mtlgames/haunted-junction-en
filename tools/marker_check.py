"""Phase-5 check: the marker build boots, reaches every scene and shows every text whole, and the font draws every glyph.

usage: python -X utf8 tools/marker_check.py      about 6 minutes; exit 1 when a step fails
Steps: build the marker disc; every scene of scenes.lua on it (check_debug.py), every page in the viewer; then, on those
shots: every text found pixel by pixel (drawn.py), the pictures as on the original disc (same_art.py); every rewritten
typing script played to its end (walk.py); all ASCII characters (torture.py); the width gate (boxes_check.py --shots).
same_art.py needs the original's shots (check_debug.py without --rom): scenes that have none are run first.
Logs: work/tmp/marker_check/.
"""
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "work/tmp/marker_check"
CUE = "build/marker.cue"


def step(name, *cmd):
    t = time.time()
    r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    lines = (r.stdout + r.stderr).strip().splitlines()
    (LOGS / f"{name}.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {name} ({time.time() - t:.0f}s)", flush=True)
    for ln in [] if r.returncode == 0 else lines[-15:]:
        print("     ", ln[:200], flush=True)
    return r.returncode == 0


def together(*steps):
    with ThreadPoolExecutor(len(steps)) as ex:
        return all(list(ex.map(lambda s: step(*s), steps)))


def originals():
    """Scenes the original disc has no shot of yet."""
    names = [ln.split("\t")[0] for ln in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
             if ln and not ln.startswith("#")]
    return [n for n in names if not (ROOT / f"work/states/scenes/{n}.png").exists()]


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    ok = step("build", "tools/build.py", "--marker")
    lost = originals()
    if ok and lost:
        ok = step("original", "tools/debug/check_debug.py", "--jobs", "10", "--only", f"^({'|'.join(lost)})$")
    ok = ok and step("scenes", "tools/debug/check_debug.py", "--rom", CUE, "--jobs", "10", "--only", ".")
    ok = ok and step("viewer", "tools/debug/viewer.py", "--all", "--rom", CUE)
    ok = ok and together(("drawn", "tools/debug/drawn.py", "build/marker.json"), ("same_art", "tools/debug/same_art.py"),
                         ("boxes", "tools/boxes_check.py", "--shots"))
    ok = ok and step("walk", "tools/debug/walk.py", "--rom", CUE)
    ok = ok and step("torture", "tools/torture.py")
    print("marker check ok" if ok else "marker check FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
