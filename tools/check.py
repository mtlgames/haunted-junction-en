"""check.py: the repo's one-command check (the pre-commit hook runs it).

Runs every tests/test_*.py in its own process (the slow ones in PARTS), several at once, then `batches.py lint` and
`boxes_check.py`. Each job's output is printed only when it fails. Exit 1 on any failure, or when no test ran.
Without the dump, the BIOS and the disc tools (disc.missing()) everything that reads the disc skips itself, and the last
line says so.
"""
import os
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

import disc
from disc import ROOT

WORKERS = max(2, min(6, (os.cpu_count() or 4) // 2))
PARTS = {"test_insert": 2, "test_build": 3, "test_extract": 4}  # slow files: their tests, dealt out to so many processes
LINTS = (["tools/batches.py", "lint"], ["tools/boxes_check.py"])


def run(job):
    name, args = job
    t = time.time()
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return name, r.returncode, time.time() - t, r.stdout + r.stderr


def cases(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from cases(t)
        else:
            yield t.id()


def test_jobs(name):
    """One job for a test file, or one for each of its PARTS; a file that does not load is one job, which then fails."""
    parts = PARTS.get(name, 1)
    if parts > 1:
        loader = unittest.TestLoader()
        ids = list(cases(loader.loadTestsFromName(f"tests.{name}")))
        if ids and not loader.errors:
            return [(f"{name} {k + 1}/{parts}", ["-m", "unittest", *ids[k::parts]]) for k in range(parts) if ids[k::parts]]
    return [(name, ["-m", "unittest", f"tests/{name}.py"])]


def main():
    names = sorted((p.stem for p in (ROOT / "tests").glob("test_*.py")), key=lambda n: (n not in PARTS, n))
    if not names:
        print("check FAILED: no tests/test_*.py found")
        return 1
    lacks = disc.missing()
    if not lacks:
        disc.pristine()  # once, before the jobs that all read it
    sys.path.insert(0, str(ROOT))
    jobs = [j for n in names for j in test_jobs(n)] + [(" ".join(c), c) for c in LINTS]
    ok = True
    with ThreadPoolExecutor(WORKERS) as pool:
        for name, code, secs, out in pool.map(run, jobs):
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name} ({secs:.1f}s)")
            if code:
                ok = False
                print(out)
    print(("check ok" if ok else "check FAILED")
          + (f", but nothing that reads the disc was checked; missing: {', '.join(lacks)}" if lacks else ""))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
