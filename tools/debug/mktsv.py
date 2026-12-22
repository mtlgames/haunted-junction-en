"""Write tools/debug/scenes.tsv (what scene_states.py reads) from tools/debug/scenes.lua.

usage: python -X utf8 tools/debug/mktsv.py            rewrite it
       python -X utf8 tools/debug/mktsv.py --check    exit 1 when it is out of date
The emulator's own Lua reads scenes.lua, so nothing else has to be installed.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

ROM = "rom/Haunted Junction - Seitokai Badge o Oe! (Japan).cue"
TSV = ROOT / "tools/debug/scenes.tsv"
HEAD = "# scene<TAB>flag. Written by tools/debug/mktsv.py from scenes.lua: edit that file, not this one.\n"


def main():
    out = ROOT / "work/tmp/mktsv"
    out.mkdir(parents=True, exist_ok=True)
    new = out / "scenes.tsv"
    new.unlink(missing_ok=True)
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), ROM, "--out", str(out),
                        "--script", "tools/debug/warp.lua", "--var", f"LIST='{new.as_posix()}'", "--frames", "2"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not new.exists():
        sys.exit(f"mktsv: the emulator wrote no list (exit {r.returncode}): {r.stdout[-400:]}{r.stderr[-400:]}")
    text = HEAD + new.read_text(encoding="utf-8")
    n = text.count("\n") - 1
    if "--check" in sys.argv:
        if not TSV.exists() or TSV.read_text(encoding="utf-8") != text:
            sys.exit("scenes.tsv is out of date: run tools/debug/mktsv.py")
        print(f"scenes.tsv matches scenes.lua, {n} scenes")
        return
    TSV.write_text(text, encoding="utf-8", newline="\n")
    print(f"{TSV.relative_to(ROOT)}: {n} scenes")


if __name__ == "__main__":
    main()
