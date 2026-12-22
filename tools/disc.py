"""disc.py: the original disc, its unpacked copy in work/disc/tree, and what this clone lacks to work with them.

pristine() unpacks into a temporary folder and renames it when complete: whoever sees work/disc/tree sees all of it, also
when several processes start at once on a fresh clone.
"""
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Haunted Junction - Seitokai Badge o Oe! (Japan).bin"
TREE = ROOT / "work/disc/tree"
EXE = "SLPS_006.68"


def missing():
    """What the build and the disc checks need and this clone does not have (none of it can be in git)."""
    need = {"the dump in rom/": ROM.is_file(), "tools/bios/scph5500.bin": (ROOT / "tools/bios/scph5500.bin").is_file(),
            "tools/mkpsxiso": (ROOT / "tools/mkpsxiso").is_dir(), "tools/armips": (ROOT / "tools/armips").is_dir()}
    return [name for name, there in need.items() if not there]


def tool(name):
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
    run([tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", Path(image).resolve()], folder)
    return folder / "tree"


def pristine():
    """work/disc/tree, unpacked first if it is missing."""
    if (TREE / EXE).is_file():
        return TREE
    TREE.parent.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="unpack-", dir=TREE.parent))
    try:
        new = unpack(ROM, folder)
        if not (new / EXE).is_file():
            sys.exit(f"dumpsxiso left no {EXE}")
        for wait in (0.2, 1, 3, None):
            try:
                new.rename(TREE)
                (folder / "layout.xml").replace(TREE.with_name("layout.xml"))
                break
            except OSError as e:
                if (TREE / EXE).is_file():
                    break  # another process was faster
                if wait is None:
                    sys.exit(f"cannot put the unpacked disc at {TREE}: {e}. If an unfinished one is there, delete it.")
                time.sleep(wait)  # Windows: a virus scanner may still hold a new file
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return TREE
