"""Who calls what, and who touches which variable, in the annotated disassembly (tools/mdis.py writes it).

usage: python -X utf8 tools/xref.py up ADDR [DEPTH]    the callers of the function holding ADDR, as a tree
       python -X utf8 tools/xref.py var ADDR [END]     every instruction touching ADDR (..END), with its function
       python -X utf8 tools/xref.py fn ADDR            the function holding ADDR, one compact line per instruction
       python -X utf8 tools/xref.py ptr LO HI          data words pointing into LO..HI (handler and jump tables)
Function starts are jal targets plus code addresses found in data tables after a jr $ra.
"""
import bisect
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASM = ROOT / "work/re/exe.asm"
EXE = ROOT / "work/disc/tree/SLPS_006.68"
BASE = 0x8000F800
CODE = (0x800127D0, 0x80064600)
LINE = re.compile(r"([0-9a-f]{8}) (\S+) *(.*?)(?:  ; ([0-9a-f]{8}) ?(.*))?$")


class Asm:
    def __init__(self):
        self.ins = []
        for ln in ASM.read_text(encoding="utf-8").splitlines():
            m = LINE.match(ln)
            if m:
                self.ins.append((int(m[1], 16), m[2], m[3].strip(), int(m[4], 16) if m[4] else None, m[5] or ""))
        self.exe = EXE.read_bytes()
        code = [i for i in self.ins if i[0] < CODE[1]]
        starts = {int(o, 16) for _, m, o, _, _ in code if m == "jal"}
        after_ret = {code[i + 2][0] for i in range(len(code) - 2) if code[i][1] == "jr" and code[i][2] == "$ra"}
        self.ptrs = {}
        for o in range(0x800, len(self.exe) - 3, 4):
            v = struct.unpack_from("<I", self.exe, o)[0]
            if CODE[0] <= v < CODE[1] and v % 4 == 0 and not CODE[0] <= o + BASE < CODE[1]:
                self.ptrs.setdefault(v, []).append(o + BASE)
        starts |= after_ret & (set(self.ptrs) | {i[3] for i in code if i[3]})
        self.starts = sorted(starts)
        self.calls = {}
        for a, m, o, _, _ in code:
            if m == "jal":
                self.calls.setdefault(int(o, 16), []).append(a)

    def fn(self, a):
        i = bisect.bisect_right(self.starts, a) - 1
        return self.starts[i] if i >= 0 else 0

    def body(self, a):
        s = self.fn(a)
        i = bisect.bisect_right(self.starts, s)
        e = self.starts[i] if i < len(self.starts) else CODE[1]
        return [x for x in self.ins if s <= x[0] < e]


def up(asm, a, depth, ind=0, seen=None):
    seen = set() if seen is None else seen
    f = asm.fn(a)
    tabs = " ".join(f"{p:08x}" for p in asm.ptrs.get(f, [])[:6])
    code_refs = " ".join(f"{i[0]:08x}" for i in asm.ins if i[3] == f and i[1] == "addiu")
    print("  " * ind + f"F_{f:08x}" + (f" in table {tabs}" if tabs else "")
          + (f" loaded at {code_refs}" if code_refs else "") + (" (seen)" if f in seen else ""))
    if f in seen or depth == 0:
        return
    seen.add(f)
    for g in sorted({asm.fn(c) for c in asm.calls.get(f, [])}):
        up(asm, g, depth - 1, ind + 1, seen)


def main():
    asm = Asm()
    cmd, a = sys.argv[1], int(sys.argv[2], 16)
    if cmd == "up":
        up(asm, a, int(sys.argv[3]) if len(sys.argv) > 3 else 6)
    elif cmd == "var":
        end = int(sys.argv[3], 16) if len(sys.argv) > 3 else a
        by = {}
        for i in asm.ins:
            if i[3] is not None and a <= i[3] <= end:
                by.setdefault(asm.fn(i[0]), []).append(f"{i[0]:08x}:{i[1]}" + (f"@{i[3]:08x}" if end > a else ""))
        for f, u in sorted(by.items()):
            print(f"F_{f:08x}  " + " ".join(u))
    elif cmd == "fn":
        for i in asm.body(a):
            print(f"{i[0]:08x} {i[1]} {i[2]}" + (f" ;{i[3]:08x} {i[4]}" if i[3] else ""))
    elif cmd == "ptr":
        hi = int(sys.argv[3], 16)
        for v in sorted(asm.ptrs):
            if a <= v < hi:
                print(f"{v:08x} <- " + " ".join(f"{p:08x}" for p in asm.ptrs[v]))


if __name__ == "__main__":
    main()
