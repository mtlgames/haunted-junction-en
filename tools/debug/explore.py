"""Try scenes that have no name yet: warp to each SCENE[:STEP[:CHAR[:STAGE]]] (hex:hex:dec:dec), six at a time.

usage: python -X utf8 tools/debug/explore.py [--frames 3400] [--every 150] [--press "600:start"] [--rom X] 1a:0:1:3 ..
Writes work/qa/ex/<name>/ (sheet.png, log.txt) and prints the scene:step trail after the warp.
"""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

ROM = "rom/Haunted Junction - Seitokai Badge o Oe! (Japan).cue"


def one(spec, a):
    p = (spec.split(":") + ["0", "0", "0"])[:4] if spec.count(":") < 3 else spec.split(":")
    out = ROOT / "work/qa/ex" / (spec.replace(":", "_") + a.tag)
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), a.rom, "--out", str(out),
                        "--script", "tools/lua/trace.lua", "--script", "tools/debug/warp.lua",
                        "--var", "SCENE='explore'", "--var", f"EXPLORE={{0x{p[0]},0x{p[1]},{p[2]},{p[3]}}}",
                        "--var", f"PRESS='{a.press}'", "--var", f"XPOKE={a.poke}", "--var", f"XWHEN={a.when}",
                        "--var", f"WATCH='{a.watch}'",
"--frames", str(a.frames), "--shot-every", str(a.every), "--sheet"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = (out / "log.txt").read_text(encoding="utf-8", errors="replace") if (out / "log.txt").exists() else ""
    tail = log.split("WARP ", 1)[1] if "WARP " in log else "NO WARP " + r.stdout[-300:]
    trail = " ".join(f"{m[1]}@{m[0]}" for m in re.findall(r"TRACE f(\d+) t0 (\S+)", tail))
    return f"{spec} rc {r.returncode} {trail or tail[-200:]}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="+")
    ap.add_argument("--frames", type=int, default=3400)
    ap.add_argument("--every", type=int, default=150)
    ap.add_argument("--press", default="")
    ap.add_argument("--poke", default="nil", help="Lua table of extra bytes, {[0x801367DC]=1}")
    ap.add_argument("--when", default="nil", help="Lua list, see warp.lua: {{0,0,{},4,0}} = in a match, go to 04:0")
    ap.add_argument("--watch", default="", help="hex addresses whose bytes go in the TRACE lines")
    ap.add_argument("--tag",default="", help="suffix of the run folder")
    ap.add_argument("--rom", default=ROM)
    a = ap.parse_args()
    with ThreadPoolExecutor(6) as ex:
        for line in ex.map(lambda s: one(s, a), a.spec):
            print(line, flush=True)


if __name__ == "__main__":
    main()
