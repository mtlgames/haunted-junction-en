"""Phase-6 check: the whole script is translated, reviewed chapter by chapter, and every drawn text is English.

    python -X utf8 tools/translate_check.py

Runs side by side, exit 0 only if all pass:
- `batches.py lint` (nothing untranslated, names per glossary.md) and `boxes_check.py` (all of it fits its box);
- `batches.py chapters` gives the chapters that the reviewers read, so the story pass is current, and every one has an
  ok/fixed verdict (`qa_gate.py check`);
- `gfx.py check`, and every row of the survey table in docs/re/graphics.md is marked `done` or `keep`.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def story():
    code, out = run("tools/batches.py", "chapters")  # a changed line changes its chapter, and the gate then fails
    if code:
        return code, out
    return run(Path(SKILL) / "scripts/qa_gate.py", "check", STORY / "manifest.tsv", STORY / "verdicts")


def survey(text=None):
    """The rows of the graphics survey that are neither redrawn nor kept."""
    text = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8") if text is None else text
    rows = [[c.strip() for c in ln.strip("|\n ").split("|")] for ln in text.splitlines() if re.match(r"\|\s*\d+\s*\|", ln)]
    left = [r for r in rows if not re.match(r"(done|keep)\b", r[-1])]
    if not rows:
        return 1, "docs/re/graphics.md: no survey rows found"
    return (1 if left else 0), "\n".join([f"row {r[0]} not done: {r[-1]}" for r in left]
                                         + [f"{len(rows)} graphics rows, {len(left)} open"])


def main():
    jobs = {"script": lambda: run("tools/batches.py", "lint"), "boxes": lambda: run("tools/boxes_check.py"),
            "story pass": story, "graphics": lambda: run("tools/gfx.py", "check"), "graphics survey": survey}
    bad = 0
    with ThreadPoolExecutor(len(jobs)) as pool:
        for name, (code, out) in zip(jobs, pool.map(lambda f: f(), jobs.values())):
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name}: {out.splitlines()[-1] if out else ''}")
            if code:
                bad += 1
                print(out)
    print("translate check FAILED" if bad else "translate check ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
