"""build.py: unpack the original disc, apply the English edits, repack it.

    python -X utf8 tools/build.py              # -> build/haunted_en.bin + .cue
    python -X utf8 tools/build.py --identity   # unpack, repack with no edits: exit 0 only if byte-identical (phase-3 check)
    python -X utf8 tools/build.py --marker     # -> build/marker.bin: every box full, with its text's id
    python -X utf8 tools/build.py --qa "w020=Choose a character."   # -> build/qa.bin: the English with one text replaced

Every build starts from a fresh unpack in a temporary folder under work/tmp/, so work/disc/tree (the recon copy) can't
leak into it. EDITS lists the functions that change the unpacked files; each takes the tree's Path. Files may change
size: mkpsxiso lays the disc out again and the game finds files by name (docs/re/disc.md). A file name that is not on
the original disc is an error, because layout.xml would leave it out without a word.
"""
import argparse
import contextlib
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import check_rom
import gfx
import marker as marker_
import menus
import recon_check
import story
from exe import FREE_HI, Exe

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Haunted Junction - Seitokai Badge o Oe! (Japan).bin"
OUT = ROOT / "build/haunted_en.bin"
TMP = ROOT / "work/tmp"

MARKER = ROOT / "build/marker.bin"
DRAWN = "drawn.json"  # what an English build shows, line by line: copied beside the image as <name>.json for the QA tools


def english(tree, marker=False, override=None):
    """Put the text of script/ on the disc; the Exe with its write log. marker: ids and filler instead
    (tools/marker.py); override: id -> text."""
    recon_check.unpack()  # the pristine tree the tools read
    override = dict(override or {})
    texts = [marker_.story_texts(), marker_.menu_texts()] if marker else [
        {e["id"]: story.text_of(e) for n in story.names() for e in story.load(n)},
        {e["id"]: menus.text_of(e) for e in menus.load()}]
    for t in texts:
        t.update({k: override.pop(k) for k in list(override) if k in t})
    if override:
        sys.exit(f"no such text: {', '.join(override)}")
    exe = Exe(tree)
    exe.text_code()
    try:
        rows = story.insert(tree, exe, texts[0])
        used = menus.insert(tree, exe, texts[1])
        if not marker:  # the marker check compares the pictures with the original's
            gfx.insert(tree, exe)
    except ValueError as e:
        sys.exit(f"build: {e}")
    exe.save()
    drawn = {"pages": {i: p.rows for i, p in rows.items()}, "menus": menus.drawn(texts[1])}
    (tree.parent / DRAWN).write_text(json.dumps(drawn, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"letter cells used of {menus.CELLS}: " + ", ".join(f"{k} {n}" for k, n in used.items())
          + f"; {FREE_HI - exe.free} bytes free in the EXE")
    return exe


EDITS = [english]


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
        if (folder / DRAWN).exists():
            shutil.copyfile(folder / DRAWN, out.with_suffix(".json"))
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
    ap.add_argument("--marker", action="store_true", help="fill every box to its limit, with the text's id")
    ap.add_argument("--qa", metavar="ID=TEXT", action="append", default=[], help="show TEXT for one entry (repeatable)")
    ap.add_argument("--out", type=Path, help="default: build/haunted_en.bin, with --marker build/marker.bin")
    args = ap.parse_args()
    check_rom.check()
    if args.identity:
        want, got = identity()
        print(f"identity {'ok' if got == want else 'FAILED'}: original {want}, rebuilt {got}")
        return 0 if got == want else 1
    out, edits = OUT, EDITS
    if args.marker or args.qa:
        qa = dict(q.split("=", 1) for q in args.qa)
        out = MARKER if args.marker else OUT.with_name("qa.bin")
        edits = [lambda tree: english(tree, args.marker, {k: v.replace("\\n", "\n") for k, v in qa.items()})]
    out = make(args.out or out, edits)
    print(f"{out}  {out.stat().st_size} bytes  sha1 {sha1(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
