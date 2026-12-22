"""Phase-8 check: the built English disc boots, every sheet of its tour has a current verdict, every text was seen on it.

usage: python -X utf8 tools/qa_check.py      about a minute; exit 1 when a step fails, all steps run side by side
  smoke      cold boot of build/haunted_en.cue to the title screen
  tour       every sheet in work/qa/manifest.tsv has the verdict ok or fixed, and was made from this very build
  story      every chapter has a current story-pass verdict
  textcover  every text the build drew was found on the screen, pixel by pixel, by tools/tour.py, or is listed with a
             reason in docs/text_unshown.tsv; the list of texts belongs to this build
  cases      every case of the tour finished on this very build, and no centred menu text is off centre (tour.py --check)
  same_art   the pictures are the original's (tools/debug/same_art.py on the tour's warps)
Before it: tools/build.py, tools/tour.py (and --jp once), then the reviews (AGENTS.md, QA).
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
GATE = f"{SKILL}/scripts/qa_gate.py"
STEPS = {
    "smoke": [f"{SKILL}/scripts/emu.py", "build/haunted_en.cue", "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt",
              "--smoke"],
    "tour": [GATE, "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"],
    "story": [GATE, "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
    "cases": ["tools/tour.py", "--check"],
    "same_art": ["tools/debug/same_art.py", "work/qa/run/haunted_en", "--tour"],
}
COVER = [f"{SKILL}/scripts/textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"]


def step(name, cmd):
    t = time.time()
    r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    lines = (r.stdout + r.stderr).strip().splitlines()
    text = f"{'ok  ' if r.returncode == 0 else 'FAIL'} {name} ({time.time() - t:.0f}s) {lines[-1][:160] if lines else ''}"
    return r.returncode == 0, "\n".join([text, *("      " + ln[:200] for ln in ([] if r.returncode == 0 else lines[-15:]))])


def main():
    if not (ROOT / "build/haunted_en.json").exists() or not json.loads(
            (ROOT / "build/haunted_en.json").read_text(encoding="utf-8")):
        sys.exit("qa_check: no build, run tools/build.py")
    r = subprocess.run([sys.executable, "-X", "utf8", GATE, "init", "work/qa/story/manifest.tsv", "work/qa/story/chapters",
                        "--glob", "*.txt"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    ok = r.returncode == 0
    with ThreadPoolExecutor(len(STEPS)) as ex:
        for good, text in ex.map(lambda s: step(*s), STEPS.items()):
            print(text, flush=True)
            ok &= good
    good, text = step("textcover", COVER)  # reads what "cases" has just written again from the shots
    print(text)
    ok &= good
    print("qa check ok" if ok else "qa check FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
