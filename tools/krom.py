"""The PS1 BIOS kanji font (Krom), and .KNJ <-> text through it.

.KNJ files hold text already drawn with this font: 16 cells to a line, each cell 16x15 1bpp (30 bytes).
usage: python -X utf8 tools/krom.py FILE.KNJ..        decode to text, one line per 16 cells
       python -X utf8 tools/krom.py --stats FILE..    unknown cells only
"""
import argparse
import functools
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIOS = ROOT / "tools/bios/scph5500.bin"
FONT_OFF = 0x66000
CELL = 30
COLS = 16
# Shift-JIS ranges of the non-kanji block, in ROM order (524 cells), then level-1 kanji from 889F.
NON_KANJI = [(0x8140, 0x81AC), (0x81B8, 0x81BF), (0x81C8, 0x81CE), (0x81DA, 0x81E8), (0x81F0, 0x81F7),
             (0x81FC, 0x81FC), (0x824F, 0x8258), (0x8260, 0x8279), (0x8281, 0x829A), (0x829F, 0x82F1),
             (0x8340, 0x8396), (0x839F, 0x83B6), (0x83BF, 0x83D6), (0x8440, 0x8460), (0x8470, 0x8491),
             (0x849F, 0x84BE)]


def _codes():
    for lo, hi in NON_KANJI + [(0x889F, 0x9872)]:
        for c in range(lo, hi + 1):
            t = c & 0xFF
            if 0x40 <= t <= 0xFC and t != 0x7F:
                yield c


@functools.cache
def font():
    """char -> 30-byte cell, in ROM order."""
    rom = BIOS.read_bytes()
    out = {}
    for i, code in enumerate(_codes()):
        ch = code.to_bytes(2, "big").decode("cp932")
        out[ch] = rom[FONT_OFF + i * CELL:FONT_OFF + (i + 1) * CELL]
    return out


# Level-2 kanji the BIOS font lacks, drawn by hand in the .KNJ files (read from context).
EXTRA = {"憑": "000047fc244007f8044007f8144027fc40048554094401184884481287f2",
         "璧": "00207efc42487e5040fc7e20a2fcbe2000207ffc01003ff801200110fffe",
         "晰": "01060138f12097e09120913e93a4f3a49364952495249544f14401840104"}


@functools.cache
def reverse():
    """cell -> char; the first char wins where two share a drawing."""
    out = {}
    for ch, cell in font().items():
        out.setdefault(cell, ch)
    for ch, cell in EXTRA.items():
        out[bytes.fromhex(cell)] = ch
    return out


def lines(data):
    """Decode a .KNJ to a list of (text, [unknown cell indexes])."""
    rev, res = reverse(), []
    cs = [data[i:i + CELL] for i in range(0, len(data), CELL)]
    for i in range(0, len(cs), COLS):
        text, bad = "", []
        for k, c in enumerate(cs[i:i + COLS]):
            ch = rev.get(c)
            if ch is None:
                bad.append(i + k)
                ch = "〓"
            text += ch
        res.append((text, bad))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()
    for f in a.files:
        ls = lines(Path(f).read_bytes())
        bad = [b for _, bs in ls for b in bs]
        if a.stats:
            if bad:
                print(Path(f).name, len(bad), "unknown cells:", *(f"{b:x}" for b in bad[:20]))
            continue
        print(f"== {Path(f).name}  {len(ls)} lines, {len(bad)} unknown cells")
        for n, (t, _) in enumerate(ls):
            print(f"{n:2d} {t.rstrip('　')}")


if __name__ == "__main__":
    main()
