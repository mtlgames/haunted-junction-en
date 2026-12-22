"""Edits to SLPS_006.68: every write is recorded, may not touch another one, and new data goes into one free area.

The free area is the 126,720 bytes of the 20 embedded .KNJ files (docs/re/disc.md): their English versions, the text
code, longer typing scripts and menu strings share it.
"""
import collections
import struct
import subprocess
import sys
from pathlib import Path

import pages

ROOT = Path(__file__).resolve().parents[1]
NAME = "SLPS_006.68"
BASE = 0x8000F800
FREE_LO, FREE_HI = 0x800E8270, 0x80107170
CODE_LO, CODE_HI = 0x80012000, 0x80064000
TEXT_CODE, TEXT_SIZE = FREE_LO, 0x148
DEMO_PAUSE = 90
SHEET3 = 26  # texture record whose name (a file that is not on the disc) finds the third letter sheet (tools/menus.py)
PALETTES, DARK = 0x80075484, (0x0421, 0x0421, 0x8421, 0x8421)  # the white text palettes; colour 2 was unused


Write = collections.namedtuple("Write", "lo hi what old new")  # old: the bytes the writer found there


class Exe:
    def __init__(self, tree):
        self.path = Path(tree) / NAME
        self.old = self.path.read_bytes()
        self.data = bytearray(self.old)
        self.writes = []
        self.free = FREE_LO

    def u32(self, a):
        return struct.unpack_from("<I", self.data, a - BASE)[0]

    def write(self, a, data, what):
        b = a + len(data)
        for w in self.writes:
            if a < w.hi and w.lo < b:
                raise ValueError(f"{what} at {a:08X} overwrites {w.what} at {w.lo:08X}")
        if data:
            self.writes.append(Write(a, b, what, bytes(self.data[a - BASE:b - BASE]), bytes(data)))
            self.data[a - BASE:b - BASE] = data

    def add(self, data, what, align=4):
        """Put data in the free area; its address."""
        a = -(-self.free // align) * align
        if a + len(data) > FREE_HI:
            raise ValueError(f"free area full: {what} needs {a + len(data) - FREE_HI} bytes more")
        self.write(a, data, what)
        self.free = a + len(data)
        return a

    def repoint(self, old, new, what):
        """Make every pointer word and lui + addiu pair that gives old give new."""
        found = 0
        for r in pages.refs().get(old, []):
            if not CODE_LO <= r < CODE_HI:
                if self.u32(r) != old:
                    raise ValueError(f"{what}: {r:08X} does not hold {old:08X}")
                self.write(r, struct.pack("<I", new), f"pointer to {what}")
            else:
                low = self.u32(r)
                reg = low >> 21 & 31
                hi = next(r - 4 * k for k in range(1, 13)
                          if self.u32(r - 4 * k) >> 16 == 0x3C00 | reg)
                if low >> 26 != 0x09 or low >> 16 & 31 != reg:
                    raise ValueError(f"{what}: the code at {r:08X} is no lui + addiu pair")
                self.write(hi, struct.pack("<I", 0x3C000000 | reg << 16 | (new + 0x8000) >> 16), f"lui of {what}")
                self.write(r, struct.pack("<I", low & 0xFFFF0000 | new & 0xFFFF), f"addiu of {what}")
            found += 1
        if not found:
            raise ValueError(f"nothing points at {what} ({old:08X})")

    def text_code(self):
        """Reserve the space of tools/asm/text.asm and darken colour 2; save() assembles it."""
        if self.free != TEXT_CODE:
            raise ValueError("the text code comes first in the free area")
        self.free = TEXT_CODE + TEXT_SIZE
        for k, c in enumerate(DARK):
            self.write(PALETTES + 32 * k + 4, struct.pack("<H", c), "outline colour")

    def save(self, asm=True):
        self.path.write_bytes(self.data)
        if asm:
            assemble(self.path)


def assemble(path):
    """Write tools/asm/text.asm into the EXE image at path."""
    tool = next((ROOT / "tools/armips").rglob("armips*.exe"), None) or next((ROOT / "tools/armips").rglob("armips"))
    r = subprocess.run([str(tool), str(ROOT / "tools/asm/text.asm"), "-erroronwarning", "-strequ", "EXE",
                        str(Path(path).resolve()), "-equ", "TEXT_CODE", hex(TEXT_CODE), "-equ", "TEXT_END",
                        hex(TEXT_CODE + TEXT_SIZE), "-equ", "DEMO_PAUSE", str(DEMO_PAUSE), "-equ", "SHEET3", str(SHEET3)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"armips failed:\n{r.stdout}{r.stderr}")
