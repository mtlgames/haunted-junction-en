"""Build, check and package one release. Never publishes.

    python -X utf8 tools/release.py --version 1.0 [--force] [--jobs N]

In release/: the xdelta patch and a zip with the patch and its README (docs/release_readme.txt, filled in, with the font
licences). The playable disc stays in build/. Stops at the first failing stage:
  build     tools/build.py
  checks    side by side, each reported with its time: tools/check.py (tests, lint, boxes); tools/qa_check.py (cold boot,
            a verdict for every sheet and chapter, every text seen on the screen, pictures); tools/insert_check.py
            (nothing Japanese left, the disc is the one the repo builds); what a person has to have settled:
            docs/polish.md, docs/bugs.md, no placeholder in the READMEs, every manifest under work/qa/ about this disc
  patch     xdelta3 against the original; applied to the original again, the result compared byte for byte, and searched
            for original data (the skill's patchaudit.py)
  zip
No debug-off check: the debug tool is Lua outside the disc, and insert_check.py fails on any byte the build did not write.
From the skill's assets/release.py, fitted to this game: one disc, and stages that do not depend on each other run together.
"""
import argparse
import filecmp
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
GAME = "Haunted_Junction_EN"
ORIGINAL = ROOT / "rom/Haunted Junction - Seitokai Badge o Oe! (Japan).bin"
BUILT = ROOT / "build/haunted_en.bin"
README = ROOT / "docs/release_readme.txt"
FONTS = ("ark-pixel", "TitanOne", "Anton", "Bangers", "LilitaOne")  # fonts/<name>-OFL.txt (docs/fonts.md)
OFL = "SIL OPEN FONT LICENSE Version 1.1"
MAX_CARRY_MB = 1  # the patch has 0.4 MB of its own; more means that files of the original moved into it
# xdelta3's match search: the ordinary one takes seconds. The deep one takes many minutes on this disc's padding and is only
# tried when patchaudit.py finds original data in the first patch (the ordinary search can miss a match and store it).
SEARCH = ([], ["-C", "8,1,4,65536,8192,1024,1024"])
CHECKS = {
    "tests": ["tools/check.py"],
    "qa": ["tools/qa_check.py"],
    "disc": ["tools/insert_check.py", "--image", str(BUILT)],
}


def stop(stage, why):
    sys.exit(f"release stopped at {stage}: {why}")


def scripts():
    from skill import SCRIPTS  # here, because it exits without the skill, and tests/test_release.py runs without it
    return SCRIPTS


def command(cmd):
    """(exit code, output, seconds) of a Python command of this repo."""
    t = time.time()
    r = subprocess.run(PY + cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip(), time.time() - t


def sums(path):
    """'size, CRC32, MD5, SHA-1' lines for the README."""
    crc, md5, sha = 0, hashlib.md5(), hashlib.sha1()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 24):
            crc = zlib.crc32(chunk, crc)
            md5.update(chunk)
            sha.update(chunk)
    return f"  Size:   {path.stat().st_size:,} bytes\n  CRC32:  {crc:08X}\n  MD5:    {md5.hexdigest()}\n  SHA-1:  {sha.hexdigest()}"


def settled():
    """What people have to have finished; the reasons it is not, if any."""
    sys.path.append(os.path.join(scripts(), "hooks"))
    from guard_bash import PLACEHOLDER
    for name in ("docs/polish.md", "docs/bugs.md"):
        path = ROOT / name
        if not path.exists():
            yield f"no {name}"
            continue
        left = re.findall(r"(?m)^\s*[-*]\s*\[ \].*$", path.read_text(encoding="utf-8"))
        if left:
            yield f"{len(left)} open in {name}, first: {left[0].strip()[:160]}"
    for path in (ROOT / "README.md", README):
        left = sorted(set(PLACEHOLDER.findall(path.read_text(encoding="utf-8")))) if path.exists() else ["the file itself"]
        if left:
            yield f"{path.name} still lacks: {' '.join(map(str, left[:8]))}"
    known = {ROOT / "work/qa/manifest.tsv", ROOT / "work/qa/story/manifest.tsv"}  # checked by qa_check.py
    for m in sorted(set((ROOT / "work/qa").rglob("manifest.tsv")) - known):
        yield f"{m.relative_to(ROOT)}: no check reads it; finish that round or rename it to manifest.tsv.retired"


def stale_story():
    """The story pass must be about the texts of now: writes its chapters again before qa_check.py compares them."""
    code, out, _ = command(["tools/batches.py", "chapters"])
    return f"batches.py chapters failed:\n{out}" if code else None


def checks(jobs):
    bad = list(settled())
    why = stale_story()
    if why:
        bad.append(why)
    with ThreadPoolExecutor(jobs) as pool:
        for name, (code, out, secs) in zip(CHECKS, pool.map(command, CHECKS.values())):
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name} ({secs:.0f}s) {out.splitlines()[-1][:200] if out else ''}", flush=True)
            if code:
                bad.append(f"{' '.join(CHECKS[name])} exit {code}:\n{out[-3000:]}")
    if bad:
        stop("checks", "\n".join(bad))


def xdelta():
    exe = sorted((ROOT / "tools/xdelta3").glob("xdelta3*.exe")) or sorted((ROOT / "tools/xdelta3").glob("xdelta3*[!t]"))
    if not exe:
        stop("patch", "no tools/xdelta3/xdelta3*: run the skill's fetch_emu.py xdelta3")
    return str(exe[0])


def reapplied(exe, patch):
    """None when the patch turns the original into the build, else why not."""
    with tempfile.TemporaryDirectory(dir=ROOT / "work/tmp") as tmp:
        out = Path(tmp, "out.bin")
        window = str(ORIGINAL.stat().st_size)
        if subprocess.run([exe, "-f", "-d", "-B", window, "-s", str(ORIGINAL), str(patch), str(out)]).returncode:
            return "applying the patch failed"
        return None if filecmp.cmp(out, BUILT, shallow=False) else "the patched original is not the build"


def make_patch(patch):
    exe = xdelta()
    why = ""
    for search in SEARCH:  # -B: by default xdelta3 looks for matches in 64 MB only, less than the disc
        cmd = [exe, "-f", "-e", "-9", "-B", str(ORIGINAL.stat().st_size), *search, "-s", str(ORIGINAL), str(BUILT), str(patch)]
        if subprocess.run(cmd).returncode:
            stop("patch", "xdelta3 failed")
        audit = [f"{scripts()}/patchaudit.py", str(ORIGINAL), str(patch), "--built", str(BUILT), "--max-carry", str(MAX_CARRY_MB),
                 "--xdelta", exe]
        with ThreadPoolExecutor(2) as pool:
            again, checked = pool.submit(reapplied, exe, patch), pool.submit(command, audit)
        if again.result():
            stop("patch", again.result())
        code, why, _ = checked.result()
        if code == 0:
            print(f"ok   patch {patch.stat().st_size:,} bytes, applied again and compared; {why.splitlines()[-1]}")
            return
        print("the patch carries original data; trying the deep search", flush=True)
    stop("patch", why)


def licences():
    """The fonts' copyright notices, then the licence they share, once."""
    heads, body = [], set()
    for name in FONTS:
        text = (ROOT / f"fonts/{name}-OFL.txt").read_text(encoding="utf-8")
        head, _, rest = text.partition(OFL)
        body.add("\n".join(ln.rstrip() for ln in rest.splitlines()))
        notice = head.split("This Font Software is licensed")[0]
        heads.append("\n".join("  " + ln.strip() for ln in notice.splitlines() if ln.strip()))
    if len(body) != 1:
        stop("zip", "the font licences are not one and the same text: list each in full")
    return "\n\n".join(heads) + f"\n\n{'-' * 59}\n{OFL}{body.pop()}\n"


def readme(version, patch, original=ORIGINAL, built=BUILT):
    text = README.read_text(encoding="utf-8")
    for token, value in {"VERSION": version, "PATCH": patch.name, "BASE": sums(original), "PATCHED": sums(built),
                         "LICENCES": licences()}.items():
        if "{" + token + "}" not in text:
            stop("zip", f"{README.name} has no {{{token}}}")
        text = text.replace("{" + token + "}", value)
    if left := re.findall(r"\{[A-Z][A-Z0-9_]*\}", text):
        stop("zip", f"{README.name}: nothing fills in {' '.join(left)}")
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="X.Y, used in the file names")
    ap.add_argument("--force", action="store_true", help="overwrite this version's files")
    ap.add_argument("--jobs", type=int, default=len(CHECKS), help="checks at the same time")
    a = ap.parse_args()
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?", a.version):
        ap.error("--version X.Y")
    out = ROOT / "release"
    patch, zpath = out / f"{GAME}_v{a.version}.xdelta", out / f"{GAME}_v{a.version}.zip"
    there = [p.name for p in (patch, zpath) if p.exists()]
    if there and not a.force:
        stop("start", f"{', '.join(there)} already there: another --version, or --force to overwrite")
    out.mkdir(exist_ok=True)
    (ROOT / "work/tmp").mkdir(parents=True, exist_ok=True)
    for p in (patch, zpath):  # a failed run must not leave an older release that looks like its result
        p.unlink(missing_ok=True)

    code, text, secs = command(["tools/build.py"])
    if code:
        stop("build", text[-3000:])
    print(f"ok   build ({secs:.0f}s)", flush=True)
    checks(a.jobs)
    make_patch(patch)
    text = readme(a.version, patch)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(patch, patch.name)
        z.writestr("README.txt", text.replace("\n", "\r\n").encode("utf-8-sig"))
    print(f"release ok: {zpath.relative_to(ROOT).as_posix()} ({zpath.stat().st_size:,} bytes): {patch.name} + README.txt")


if __name__ == "__main__":
    main()
