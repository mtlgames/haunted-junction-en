"""What every byte of the EXE's data between code and palettes is: no text missed, no data taken for text.

regions() claims pages, typing scripts, word strings and their table, sprite lists, the save-slot row, the memory card
title, the .KNJ name and texture tables, animations, pointers into the EXE. What is left is zeros or plain data
(coordinates, demo boards, step lists; docs/re/text.md says where): gaps() returns those runs.
suspects() looks in the left-over bytes, at every offset, for something that reads as text:
  - a page (records of .KNJ lines ended by FF) with a line that no known page shows;
  - a word record of a sprite list (id 0x8000-0x8081, on screen, usual depth);
  - letters: a 4-aligned run of two or more letter ids ended by FFFF, as every word string is;
  - Shift-JIS: four or more full-width letters or kana in a row.
usage: python -X utf8 tools/textmap.py             bytes per kind, then problems; exit 1 if any
       python -X utf8 tools/textmap.py --gaps      also every run of other data with its first bytes
"""
import argparse
import collections
import functools
import re
import struct

import pages
import spawn

BASE = pages.BASE
EXE_LO, EXE_HI = 0x80010000, 0x80137000
DATA_LO, LO, HI = 0x80064000, 0x800654B4, 0x8007C8C0  # data starts; text range (text.md): first page to first palette
TEXTURE_TABLE, TEXTURES = 0x80075B54, 189
CARD_TITLE, CARD_CHARS = 0x80064390, 32               # Shift-JIS, in the save file's header at 0x8006438C
SLOT_ROW, SLOT_RECORDS = 0x8007B084, 15               # 8-byte records {id, x, slot, depth}: one row of the save list
TYPE_PAGE = 0x80042748                                # F(task, page, script)
SCRIPT_ARGS = {0xF9: 2, 0xFA: 1, 0xFB: 1}
CHAIN = 0x800654E4                                    # FB n draws page CHAIN[n]
# page -> scripts that no pair of pointers gives: one for each lead, or loaded into another register (scenes.md)
# Credits pages of Nino-kun and the Chairman, whose portrait stands at the right, from x 208: "Tomoko Kojima" ran under it.
# Sprite list record of the page's picture -> its English x (128 in the original)
CREDITS_X = {0x80078FAC: 112, 0x800790FC: 112}
PORTRAIT_X = 208
MORE_SCRIPTS ={0x80078D2C: [0x80078D38, 0x80078D40], 0x8007A9C4: [0x8007A9CC, 0x8007A9D8, 0x8007A9E4]}
# A page typed line by line beside the opening's portraits: page -> where each line's number of cells is
LINE_COUNTS = {0x8007975C: (0x8007976C, 0x80079770, 0x80079774, 0x80079778, 0x8007977A, 0x8007977C, 0x8007977E)}
# Slips of the original: (page, line) whose script stops one cell short, or never types the line.
CUT_SHORT = {(0x80078798, 6), (0x8007A74C, 4), (0x8007A858, 6)}
NOT_TYPED = {(0x8007AAB4, 6)}
SJIS = re.compile(rb"(?:\x82[\x4f-\xf1]|\x83[\x40-\x96]|\x81[\x40-\x9a]|[\x88-\x97][\x40-\x7e\x80-\xfc]){4,}")
u16, u32 = spawn.u16, spawn.u32


def script(a):
    """Bytes of the typing script at a (docs/re/scenes.md), FF included, or None."""
    e, o = pages.exe(), a - BASE
    start = o
    while o - start < 600:
        c = e[o]
        if c == 0xFF:
            return e[start:o + 1]
        if 0x10 < c < 0xF7:
            return None
        o += 1 + SCRIPT_ARGS.get(c, 0)
    return None


def loaded(at, reg):
    """Address the code at (or in the delay slot of) the call at `at` has put in reg with lui + addiu, or None."""
    for a in [at + 4, *range(at - 4, at - 60, -4)]:
        w = u32(a)
        if w >> 26 == 0x03:  # an earlier jal
            return None
        if w >> 26 == 0x09 and w >> 21 & 31 == w >> 16 & 31 == reg:
            lo = (w & 0xFFFF) - ((w & 0x8000) << 1)
            for b in range(a - 4, a - 60, -4):
                v = u32(b)
                if v >> 26 == 0x0F and v >> 16 & 31 == reg:
                    return (v << 16 & 0xFFFFFFFF) + lo & 0xFFFFFFFF
    return None


@functools.cache
def page_scripts():
    """page address -> [script addresses]."""
    known, out = dict(pages.pages()), collections.defaultdict(list)
    for a in range(LO, HI, 4):  # tables of {page, script}
        if a < CHAIN or a >= CHAIN + 20:
            p, s = u32(a), u32(a + 4)
            if p in known and LO <= s < HI and s not in known and script(s) and s not in out[p]:
                out[p].append(s)
    for a in range(EXE_LO + 0x2800, DATA_LO, 4):  # calls with both addresses built in place
        if u32(a) == 0x0C000000 | TYPE_PAGE >> 2 & 0x3FFFFFF:
            p, s = loaded(a, 5), loaded(a, 6)
            if p in known and s and script(s) and s not in out[p]:
                out[p].append(s)
    for p, ss in MORE_SCRIPTS.items():
        out[p] = ss
    return {p: s for p, s in out.items() if s}


def typed(page, s):
    """What the script at s shows: [(page, boxes)], one entry for the page and one for each page it chains to.

    A box is {"lines": [cells typed on each line], "voice": [(group, channel)]}."""
    out, box, line = [(page, [])], {"lines": [], "voice": []}, None
    b, i = script(s), 0

    def close():
        if box["lines"]:
            out[-1][1].append(dict(box))
        box.update(lines=[], voice=[])

    while i < len(b):
        c = b[i]
        if c <= 0x10:
            line = (line or 0) + c
        elif c == 0xFE:
            box["lines"].append(line or 0)
            line = None
        elif c in (0xFC, 0xF7, 0xFF):
            close()
        elif c == 0xF9:
            box["voice"].append((b[i + 1], b[i + 2]))
        elif c == 0xFB:
            close()
            out.append((u32(CHAIN + 4 * b[i + 1]), []))
        i += 1 + SCRIPT_ARGS.get(c, 0)
    return out


def animations():
    """(address, size) of every animation definition, its frame list and its sprite parts."""
    for i in range(spawn.ANIMS):
        d = u32(spawn.ANIM + i * 8)
        yield d, 12
        frames = f = u32(d + 8)
        if not EXE_LO <= frames < EXE_HI:
            continue
        while u16(f) != 0xFFFF:
            part = p = u32(f + 4)
            f += 8
            if EXE_LO <= part < EXE_HI:
                while u32(p) != 0xFFFFFFFF:
                    p += 8
                yield part, p + 4 - part
        yield frames, f + 8 - frames


@functools.cache
def regions():
    """address -> kind, for every claimed byte of DATA_LO..HI."""
    own = {}

    def claim(a, n, kind):
        for x in range(max(a, DATA_LO), min(a + n, HI)):
            own.setdefault(x, kind)

    for a, p in pages.pages():
        claim(a, 4 * len(p) + 1, "page")
    for ss in page_scripts().values():
        for s in ss:
            claim(s, len(script(s)), "typing script")
    for a, ids in spawn.words():
        if a:
            claim(a, 2 * len(ids) + 2, "word string")
    claim(spawn.WORD_TABLE, 4 * spawn.WORDS, "word table")
    for a, r in spawn.lists():
        claim(a, 12 * len(r) + 2, "sprite list")
    claim(SLOT_ROW, 8 * SLOT_RECORDS, "sprite list")
    claim(CARD_TITLE, 2 * CARD_CHARS, "memory card title")
    claim(pages.KNJ_TABLE, 4 * pages.KNJS, "file table")
    claim(TEXTURE_TABLE, 12 * TEXTURES, "file table")
    claim(spawn.ANIM, 8 * spawn.ANIMS, "animation")
    for a, n in animations():
        claim(a, n, "animation")
    for a in range(DATA_LO, HI, 4):
        if not any(x in own for x in range(a, a + 4)) and EXE_LO <= u32(a) < EXE_HI:
            claim(a, 4, "pointer")
    return own


def gaps():
    """(start, end) of the unclaimed runs that are not all zero, with zeros trimmed off both ends."""
    own, e, out, a = regions(), pages.exe(), [], DATA_LO
    while a < HI:
        b = a
        while b < HI and b not in own:
            b += 1
        if b > a:
            data = e[a - BASE:b - BASE]
            if any(data):
                out.append((b - len(data.lstrip(b"\0")), a + len(data.rstrip(b"\0"))))
        a = b + 1
    return out


def suspects():
    """(address, kind, text) of anything outside the claimed regions that reads as text."""
    own, letters, e = regions(), spawn.letters(), pages.exe()
    shown = {(f, line + k) for _, p in pages.pages() for f, line, n, _ in p if f < pages.KNJS for k in range(n)}
    for a in range(DATA_LO, HI):
        if a in own:
            continue
        p = pages.page(a)
        if p and pages.plausible(p):
            new = [(f, line + k) for f, line, n, _ in p if f < pages.KNJS for k in range(n)
                   if (f, line + k) not in shown and pages.files()[f][2][line + k]]
            if new:
                yield a, "page", " / ".join(pages.files()[f][2][k] for f, k in new)
        if a & 1:
            continue
        rid, x, y, slot, depth, _ = struct.unpack_from("<6h", e, a - BASE)
        w = rid & 0x7FFF
        if rid < 0 and w < spawn.WORDS and 0 <= x < 320 and 0 <= y < 240 and -1 <= slot < 0x200 and -1 <= depth <= 255:
            yield a, "word record", f"word {w} {spawn.word_text(spawn.words()[w][1])} at {x},{y}"
        n = 0
        while a & 3 == 0 and u16(a + 2 * n) in letters:
            n += 1
        if n >= 2 and u16(a + 2 * n) == 0xFFFF:
            yield a, "letters", "".join(letters[u16(a + 2 * k)] for k in range(n))
    for m in SJIS.finditer(e, 0, HI - BASE):
        t = m.group().decode("cp932", "replace").rstrip("　")  # padding is not part of the text
        plain = sum("\u3041" <= c <= "\u30ff" or "\uff10" <= c <= "\uff5a" for c in t)
        if m.start() + BASE not in own and len(set(t)) > 3 and 2 * plain >= len(t):
            yield m.start() + BASE, "Shift-JIS", t


def problems():
    """Coverage faults: suspects, and boxes whose lines or lengths differ from the page they type."""
    for a, kind, text in suspects():
        yield f"{a:08X}: looks like {kind}: {text}"
    known, cut, missing = dict(pages.pages()), set(), set()
    for page, ss in page_scripts().items():
        seen = collections.defaultdict(int)  # page -> lines typed by the script that types most
        for s in ss:
            for p, boxes in typed(page, s):
                rows, cells = page_rows(known[p]), [c for b in boxes for c in b["lines"]]
                seen[p] = max(seen[p], len(cells))
                cut |= {(p, n) for n, (t, c) in enumerate(zip(rows, cells)) if len(t) > c}
                if len(cells) > len(rows):
                    yield f"page {p:08X} has {len(rows)} lines, script {s:08X} types {len(cells)}"
        missing |= {(p, n) for p, k in seen.items() for n in range(k, len(page_rows(known[p])))}
    for got, want, what in ((cut, CUT_SHORT, "typed short"), (missing, NOT_TYPED, "never typed")):
        for p, n in sorted(got ^ want):
            yield f"page {p:08X} line {n} {what}: {'new' if (p, n) in got else 'listed, but it is typed in full'}"


def page_rows(p):
    """A page's lines of text by destination, '' where nothing is drawn."""
    rows = {}
    for f, line, n, dest in p:
        for k in range(n if f < pages.KNJS else 0):
            rows[dest + k] = pages.files()[f][2][line + k]
    return [rows.get(r, "") for r in range(max(rows) + 1)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gaps", action="store_true")
    a = ap.parse_args()
    g = gaps()
    for k, n in collections.Counter(regions().values()).most_common():
        print(f"{n:6d} {k}")
    print(f"{sum(y - x for x, y in g):6d} other data in {len(g)} runs, the rest zeros; {HI - DATA_LO} in all")
    if a.gaps:
        for x, y in g:
            print(f"{x:08x}-{y:08x} {y - x:5d} {pages.exe()[x - BASE:min(y, x + 24) - BASE].hex(' ')}")
    bad = list(problems())
    for b in bad:
        print("PROBLEM", b)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
