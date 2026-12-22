"""Run the independent reviews of the English with the review agent (docs/decisions.md, D7), side by side.

usage: python -X utf8 tools/review.py b001 b002 ..       batches: work/review/bNNN.txt (batches.py pairs) -> work/review/out/
       python -X utf8 tools/review.py --story [NAME ..]  chapters without a current verdict, or those whose file name
                                                         contains NAME: report -> work/qa/story/reports/, verdict ->
                                                         work/qa/story/verdicts/, Minors -> docs/polish.md
Run `batches.py chapters` first; --story brings the manifest up to date itself. Exit 1 if a review failed to run or a
chapter's verdict is an issue.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
AGENT = "claude:claude-opus-5-6:high"
STORY = ROOT / "work/qa/story"
AT_ONCE = 5


def python(script, *args, **kw):
    return subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / script), *map(str, args)],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def review(job):
    """(name, None or the error)."""
    brief, target, out = job
    out.parent.mkdir(parents=True, exist_ok=True)
    r = python("review_agent.py", AGENT, "--out", out,
               input=f"Read {brief} and follow it for {target.relative_to(ROOT).as_posix()}. "
                     "Return the report as your final message.")
    return target.stem, (r.stdout + r.stderr)[-600:] if r.returncode else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--story", action="store_true")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    if a.story:
        r = python("qa_gate.py", "init", STORY / "manifest.tsv", STORY / "chapters", "--glob", "*.txt")
        if r.returncode:
            sys.exit(r.stdout + r.stderr)
        todo = python("qa_gate.py", "todo", STORY / "manifest.tsv", STORY / "verdicts", "--size", 1).stdout
        files = [p for p in sorted((STORY / "chapters").glob("*.txt"))
                 if (any(n in p.name for n in a.names) if a.names else p.name in todo)]
        jobs = [("docs/story-reviewer-brief.md", p, STORY / "reports" / f"{p.stem}.md") for p in files]
    else:
        jobs = [("docs/reviewer-brief.md", ROOT / f"work/review/{n}.txt", ROOT / f"work/review/out/{n}.md")
                for n in a.names]
    if not jobs:
        print("nothing to review")
        return 0
    bad = 0
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for (_, _, out), (name, error) in zip(jobs, pool.map(review, jobs)):
            if error:
                bad += 1
                print(f"{name}: review FAILED\n{error}")
                continue
            print(f"{name}: {out.relative_to(ROOT).as_posix()}")
            if a.story:
                r = python("qa_gate.py", "verdict", out, STORY / "verdicts" / f"{name}.tsv", "--polish",
                           ROOT / "docs/polish.md")
                print((r.stdout + r.stderr).strip()[-600:])
                bad += r.returncode != 0
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
