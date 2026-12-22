"""build.py: unpack the original disc, apply the English edits, repack it.

    python -X utf8 tools/build.py              # -> build/haunted_en.bin + .cue
    python -X utf8 tools/build.py --identity   # unpack, repack with no edits: exit 0 only if byte-identical (phase-3 check)

Every build starts from a fresh unpack in a temporary folder under work/tmp/, so work/disc/tree (the recon copy) can't
leak into it. EDITS lists the functions that change the unpacked files; each takes the tree's Path. Files may change
size: mkpsxiso lays the disc out again and the game finds files by name (docs/re/disc.md). A file name that is not on
the original disc is an error, because layout.xml would leave it out without a word.
"""
import argparse
import contextlib
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Haunted Junction - Seitokai Badge o Oe! (Japan).bin"
OUT = ROOT / "build/haunted_en.bin"
TMP = ROOT / "work/tmp"

EDITS = []


def disc_tool(name):
    for p in sorted((ROOT / "tools/mkpsxiso").rglob(name + "*")):
        if p.is_file() and p.stem == name:
            return p
    sys.exit(f"{name} not found in tools/mkpsxiso: run the skill's fetch_emu.py mkpsxiso")


def run(cmd, cwd):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.returncode:
        sys.exit(f"{Path(cmd[0]).name} failed ({r.returncode}):\n{(r.stdout + r.stderr)[-2000:]}")


def unpack(image, folder):
    """Unpack image into folder/tree and folder/layout.xml (which names the tree by relative path)."""
    run([disc_tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", Path(image).resolve()], folder)
    return folder / "tree"


def files(tree):
    return {p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()}


def make(out, edits):
    """Build out (.bin) and its .cue from the original disc with the given edit functions."""
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with workdir() as folder:
        tree = unpack(ROM, folder)
        before = files(tree)
        for edit in edits:
            edit(tree)
        if files(tree) != before:
            sys.exit(f"edits added or removed disc files: {sorted(files(tree) ^ before)}")
        run([disc_tool("mkpsxiso"), "-y", "-q", "-o", out, "-c", out.with_suffix(".cue"), "layout.xml"], folder)
    return out


@contextlib.contextmanager
def workdir():
    TMP.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="build-", dir=TMP))
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def identity():
    """(SHA-1 of the original, SHA-1 of an unedited rebuild)."""
    with workdir() as folder:
        return sha1(ROM), sha1(make(folder / "identity.bin", []))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="repack with no edits and compare with the original")
    args = ap.parse_args()
    check_rom.check()
    if args.identity:
        want, got = identity()
        print(f"identity {'ok' if got == want else 'FAILED'}: original {want}, rebuilt {got}")
        return 0 if got == want else 1
    make(OUT, EDITS)
    print(f"{OUT.relative_to(ROOT).as_posix()}  {OUT.stat().st_size} bytes  sha1 {sha1(OUT)}  ({len(EDITS)} edits)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
