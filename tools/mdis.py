"""Annotated disassembly of the whole EXE, for reading and grepping.

usage: python -X utf8 tools/mdis.py [OUT]      default work/re/exe.asm
Each lui+addiu/ori/load/store pair and $gp access is annotated with the address, and the string there if any;
"F_xxxxxxxx:" marks jal targets with their callers.
"""
import collections
import re
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT / "work/disc/tree/SLPS_006.68"
BASE = 0x8000F800  # RAM address of file offset 0


def cstr(exe, va):
    o = va - BASE
    if 0x800 <= o < len(exe):
        m = re.match(rb"[\x20-\x7e\n]{3,60}", exe[o:o + 60])
        if m:
            return repr(m.group().decode())
    return ""


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "work/re/exe.asm")
    out.parent.mkdir(parents=True, exist_ok=True)
    exe = EXE.read_bytes()
    pc0 = struct.unpack_from("<I", exe, 0x10)[0]
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    md.skipdata = True
    end = 0x80078000
    start = 0x800127D0
    ins = list(md.disasm_lite(exe[start - BASE:end - BASE], start))
    calls = collections.defaultdict(list)
    for a, _, m, o in ins:
        if m == "jal":
            calls[int(o, 16)].append(a)
    gp = None
    for i, (a, _, m, o) in enumerate(ins):
        if m == "lui" and o.startswith("$gp"):
            for _, _, m2, o2 in ins[i + 1:i + 3]:
                if m2 == "addiu" and o2.startswith("$gp"):
                    gp = (int(o.split(", ")[1], 0) << 16) + int(o2.split(", ")[2], 0)
            break
    regs = {}
    with out.open("w", encoding="utf-8") as f:
        print(f"; pc0 {pc0:08x} gp {gp and hex(gp)}", file=f)
        for a, _, m, o in ins:
            if a in calls:
                cs = calls[a]
                print(f"\nF_{a:08x}:  ; {len(cs)} callers " + " ".join(f"{c:x}" for c in cs[:12]), file=f)
                regs = {}
            note = ""
            p = o.split(", ")
            if m == "lui":
                regs[p[0]] = int(p[1], 0) << 16
            else:
                mm = re.match(r"(-?\w+)\((\$\w+)\)$", p[-1])
                va = None
                if mm:
                    b = gp if mm[2] == "$gp" else regs.get(mm[2])
                    if b is not None:
                        va = b + int(mm[1], 0) & 0xFFFFFFFF
                elif m in ("addiu", "ori") and len(p) == 3:
                    b = gp if p[1] == "$gp" else regs.get(p[1])
                    if b:
                        va = b + int(p[2], 0) & 0xFFFFFFFF
                if va and va >= 0x80010000:
                    note = f"  ; {va:08x} {cstr(exe, va)}"
                if not m.startswith(("s", "b", "j", "mult", "div", "nop")) or m in ("sll", "sra", "srl", "subu", "slt", "sltu"):
                    regs.pop(p[0], None)
                    if m == "addiu" and va and not mm:
                        regs[p[0]] = va
            print(f"{a:08x} {m:7} {o}{note}", file=f)
    print(out, len(ins), "instructions, gp", gp and hex(gp))


if __name__ == "__main__":
    main()
