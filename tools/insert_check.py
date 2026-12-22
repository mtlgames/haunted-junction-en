"""insert_check.py: what the English build really put on the disc, read back from the finished image.

    python -X utf8 tools/insert_check.py        # builds into work/tmp/, unpacks, checks; exit 1 on any problem
        --image build/haunted_en.bin            # that disc must be the one checked (tools/release.py)

tests/test_insert.py runs the same checks (so tools/check.py and the pre-commit hook do) and breaks a copy of the build
in many places to see that they notice. Nothing here trusts the build's own bookkeeping:
- files: only the files named in changing() differ from the original disc, and all of those do;
- exe: every changed byte was written on purpose, over the original's bytes, and still holds what was written
  (tools/romdiff.py with the build's write log), in a structure that may change (permitted()); the text code is what
  text.asm assembles to, only at HOOKS and in its own space, over the expected instructions, and nothing jumps into a hook;
- japanese: no Shift-JIS text is left in the code and data;
- pointers: everything that pointed at a typing script points at its new place, nothing at a place it left;
- pages, scripts, menus, pictures: every text is followed from its record to its pixels and compared with script/ and gfx/.
What it can't see: how a scene looks (phase 8, tools/marker_check.py) and text nobody extracted (tools/textmap.py).
"""
import argparse
import collections
import functools
import json
import struct
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import build
import exe as exe_
import font
import gfx
import menus
import pages
import romdiff
import screens
import spawn
import story
import tex
import textmap

BASE = exe_.BASE
# The instructions tools/asm/text.asm replaces, as they are on the original disc
HOOKS = {0x8003A064: (0x0C00E844,), 0x800239FC: (0x3402001E,), 0x800360D8: (0x0C00AD55,), 0x80032AC0: (0x0C00C9C4,),
         0x80032B70: (0xAC400098, 0xAC400094, 0xAC400084, 0xAC400080, 0xAC400070, 0xAC40006C, 0xAC40005C, 0xAC400058)}
TEXT_KINDS = {"page", "typing script", "word string", "word table", "sprite list", "memory card title"}
IMMEDIATE = 0x0000FFFF


class Disc:
    """An unpacked image: its files and its EXE by address."""

    def __init__(self, tree, exe=None):
        self.tree = tree
        self.exe = exe or (tree / exe_.NAME).read_bytes()

    def at(self, a, n):
        return self.exe[a - BASE:a - BASE + n]

    def u16(self, a):
        return struct.unpack_from("<H", self.exe, a - BASE)[0]

    def s16(self, a):
        return struct.unpack_from("<h", self.exe, a - BASE)[0]

    def u32(self, a):
        return struct.unpack_from("<I", self.exe, a - BASE)[0]

    @functools.cached_property
    def targets(self):
        """place -> the address it points at, for every pointer into the texts or the free area."""
        out = {}
        for lo, hi in ((pages.DATA_LO, pages.DATA_HI), (exe_.FREE_LO, exe_.FREE_HI)):
            for t, places in pages.find_refs(self.exe, lo, hi).items():
                out.update(dict.fromkeys(places, t))
        return out

    def knj(self, f):
        """The lines of .KNJ file f as the game finds them: 15 x 256 pixels each."""
        p = self.u32(pages.KNJ_TABLE + 4 * f)
        if p == 1:
            rec = next(r for r in story.RECORDS if self.u32(r) == f << 16 | 1)
            data = self.at(self.u32(rec + 4), self.u32(rec + 8))
        else:
            data = self.file(p).read_bytes()
        if len(data) > 0x8000 or len(data) % story.LINE:
            raise ValueError(f".KNJ file {f:02X} is {len(data)} bytes")
        n = len(data) // story.LINE
        bits = np.unpackbits(np.frombuffer(data, np.uint8)).reshape(n, 16, 15, 16)
        return bits.transpose(0, 2, 1, 3).reshape(n, 15, 256).astype(bool)

    def file(self, a):
        """The disc file whose name is at a."""
        name = self.exe[a - BASE:self.exe.index(b"\0", a - BASE)].decode("ascii")
        return self.tree / name.strip("\\").removesuffix(";1").replace("\\", "/")

    def word(self, w):
        p, out = self.u32(spawn.WORD_TABLE + 4 * w), []
        while p and self.u16(p + 2 * len(out)) != 0xFFFF:
            out.append(self.u16(p + 2 * len(out)))
        return out


@functools.cache
def entries():
    return [e for n in story.names() for e in story.load(n)]


@functools.cache
def english():
    """page address -> its English lines, as the build breaks them."""
    return {int(e["id"], 16): story.Page(e, e["en"]).rows for e in entries()}


# ---- files ----

def changing(new):
    """The disc files the build may change, and has to: it draws English into each of them."""
    out = {exe_.NAME} | {s[0] for s in menus.SHEETS} | {w for w, _, size in gfx.TEXTURES.values() if size is None}
    for e in entries():
        for f, _, _, _ in page(new, int(e["id"], 16)):
            if f < pages.KNJS and f not in pages.EMBEDDED:
                out.add(new.file(new.u32(pages.KNJ_TABLE + 4 * f)).relative_to(new.tree).as_posix())
    return out


def check_files(old, new):
    a, b = build.files(old.tree), build.files(new.tree)
    if a != b:
        yield f"files added or missing: {sorted(a ^ b)}"
    with ThreadPoolExecutor(8) as pool:
        same = dict(zip(sorted(a & b), pool.map(lambda f: same_file(old.tree / f, new.tree / f), sorted(a & b))))
    differ, want = {f for f, s in same.items() if not s}, changing(new)
    for f in sorted(differ - want):
        yield f"{f} changed, but no English goes there"
    for f in sorted(want - differ):
        yield f"{f} should hold English, but is the original"


def same_file(a, b):
    if a.stat().st_size != b.stat().st_size:
        return False
    with open(a, "rb") as f, open(b, "rb") as g:
        while True:
            x, y = f.read(1 << 20), g.read(1 << 20)
            if x != y:
                return False
            if not x:
                return True


# ---- the EXE ----

def script_refs():
    """typing script -> the places that point at it."""
    return {int(s, 16): pages.refs()[int(s, 16)] for e in entries() for s in e["scripts"]}


@functools.cache
def permitted():
    """Every address of the EXE that a text or picture write may touch, from the layout of the original."""
    out = {a for a, kind in textmap.regions().items() if kind in TEXT_KINDS}
    out |= {a for a in menus.STRINGS if a not in textmap.regions() and not pages.exe()[a - BASE]}  # zeros between strings
    spans = [(exe_.TEXT_CODE + exe_.TEXT_SIZE, exe_.FREE_HI - exe_.TEXT_CODE - exe_.TEXT_SIZE),
             (screens.NAMES_X, 24), (menus.TRIES_X, 2), (menus.TRIES_X + 12, 2),
             (menus.HEADING_Y, 2)]
    spans += [(r + 4, 8) for r in story.RECORDS if textmap.u32(r) & 0xFFFF == 1]
    spans += [(exe_.PALETTES + 32 * k + 4, 2) for k in range(4)]
    spans += [(menus.TEXTURES + 12 * r, 4) for _, r, *_ in menus.SHEETS[1:]]
    spans += [(a, 1) for *_, loads in menus.SHEETS for a in loads]
    spans += [(a, 1) for counts in textmap.LINE_COUNTS.values() for a in counts]
    spans += [(w + 16, s[0] * s[1] // 2) for w, _, s in gfx.TEXTURES.values() if s] + [(a, 8) for a in gfx.FRAMES]
    for refs in script_refs().values():
        for r in refs:
            spans += [(r - 48, 52)] if exe_.CODE_LO <= r < exe_.CODE_HI else [(r, 4)]  # the lui is up to 12 before
    return out.union(*(range(a, a + n) for a, n in spans))


def asm_bytes(size, folder):
    """address -> byte of all that tools/asm/text.asm writes: assembled over 00s and over FFs, those bytes come out equal."""
    got = []
    for fill in (0, 0xFF):
        path = folder / f"asm{fill:02x}.bin"
        path.write_bytes(bytes([fill]) * size)
        exe_.assemble(path)
        got.append(np.frombuffer(path.read_bytes(), np.uint8))
        path.unlink()
    return {int(i) + BASE: int(got[0][i]) for i in np.flatnonzero(got[0] == got[1])}


def check_exe(old, new, writes, asm):
    """writes: the build's log [exe.Write]; asm: asm_bytes()."""
    if new.exe[:0x800] != old.exe[:0x800] or len(new.exe) != len(old.exe):
        yield "the EXE's header or size changed"
        return
    hooks = {a + k for a, ins in HOOKS.items() for k in range(4 * len(ins))}
    code = set(range(exe_.TEXT_CODE, exe_.TEXT_CODE + exe_.TEXT_SIZE))
    if set(asm) - hooks - code:
        yield f"text.asm writes outside its hooks, first at {min(set(asm) - hooks - code):08X}"
    lost = [a for a, byte in asm.items() if new.at(a, 1)[0] != byte]
    if lost:
        yield f"{len(lost)} bytes are not what text.asm assembles to, first at {min(lost):08X}"
    for k, c in enumerate(exe_.DARK):
        if new.u16(exe_.PALETTES + 32 * k + 4) != c:
            yield f"text palette {k}: the outline is {new.u16(exe_.PALETTES + 32 * k + 4):04X}, not {c:04X}"
    for a, ins in HOOKS.items():
        if [old.u32(a + 4 * k) for k in range(len(ins))] != list(ins):
            yield f"hook {a:08X}: the original does not hold the expected instructions"
    log = [(w.lo - BASE, w.old, w.new, w.what) for w in writes]
    errors, _ = romdiff.check(old.exe, new.exe, [a - BASE for a in sorted(asm)], log)
    yield from (f"EXE (file offsets): {e}" for e in errors)
    ok = permitted()
    for a, b, what, _, _ in writes:
        stray = [x for x in range(a, b) if x not in ok or x in asm]
        if stray:
            yield f"{what}: {stray[0]:08X} is no place for it"
        if exe_.CODE_LO <= a < exe_.CODE_HI and (old.u32(a) ^ new.u32(a)) & ~IMMEDIATE:
            yield f"{what}: more than the address changed in the instruction at {a:08X}"
    inside = {a + 4 * k for a, ins in HOOKS.items() for k in range(1, len(ins))}
    for a in range(0x800127D0, exe_.CODE_HI, 4):
        if jump_target(old.u32(a), a) in inside:
            yield f"the code at {a:08X} jumps into a hook"


def jump_target(w, a):
    op = w >> 26
    if op in (2, 3):
        return (a + 4) & 0xF0000000 | (w & 0x3FFFFFF) << 2
    if op in (1, 4, 5, 6, 7):
        return a + 4 + ((w & 0xFFFF) - ((w & 0x8000) << 1)) * 4
    return None


def scripts_now(new):
    """typing script -> where it is in the new EXE, or None when its pointers disagree."""
    now, out = new.targets, {}
    for s, refs in script_refs().items():
        got = {now.get(r) for r in refs}
        out[s] = got.pop() if len(got) == 1 else None
    return out


def check_pointers(old, new):
    moved = scripts_now(new)
    for s, a in moved.items():
        if a is None:
            yield f"script {s:08X}: its pointers do not agree"
    left = {s for s, a in moved.items() if a and a != s} | set(embedded(old))
    low = collections.defaultdict(set)
    for s in left:
        low[s & 0xFFFF].add(s)
    for r, t in new.targets.items():
        if t in moved and moved[t] != t:
            yield f"{r:08X} still points at {t:08X}, where a script was"
    # an address built over a longer stretch of code than find_refs() follows
    for a in range(0x800127D0, exe_.CODE_HI, 4):
        w = new.u32(a)
        for s in low.get(w & 0xFFFF, ()) if w >> 26 in (0x09, 0x0D, 0x20, 0x21, 0x23, 0x24, 0x25) else ():
            high = {s >> 16, s + 0x8000 >> 16}
            for b in range(a - 4, max(a - 400, 0x800127D0), -4):
                v = new.u32(b)
                if v >> 26 == 0x0F and v >> 16 & 31 == w >> 21 & 31:
                    if v & 0xFFFF in high:
                        yield f"the code at {a:08X} still builds {s:08X}, which was moved"
                    break


def embedded(disc):
    """Addresses of the .KNJ files inside the EXE."""
    return [disc.u32(r + 4) for r in story.RECORDS if disc.u32(r) & 0xFFFF == 1 and disc.u32(r) >> 16 in pages.EMBEDDED]


# ---- dialogue ----

def page(disc, a):
    out = []
    while disc.at(a, 1) != b"\xff":
        out.append(tuple(disc.at(a, 4)))
        a += 4
        if len(out) > 16:
            raise ValueError(f"page {a:08X} has no end")
    return out


def check_pages(new):
    """Every page's records lead to the pixels of its English, line by line, and to nothing else."""
    known = {int(e["id"], 16) for e in entries()}
    for a, _ in pages.pages():
        if a not in known:
            yield f"page {a:08X} is in no script file"
    files = {}
    for e in entries():
        a = int(e["id"], 16)
        want, shown = english()[a], {}
        for f, line, n, dest in page(new, a):
            if f == 0xFE:
                continue
            if f >= pages.KNJS:
                yield f"page {e['id']}: still stamps a Japanese glyph (record {f:02X})"
                continue
            if f not in files:
                files[f] = new.knj(f)
            if line + n > len(files[f]):
                yield f"page {e['id']}: reads past the end of file {f:02X}"
            shown.update({dest + k: files[f][line + k] for k in range(n) if line + k < len(files[f])})
        if sorted(shown) != list(range(len(want))):
            yield f"page {e['id']}: shows rows {sorted(shown)}, the English has {len(want)}"
            continue
        for k, text in enumerate(want):
            if not np.array_equal(shown[k], font.bits(text, 256)):
                yield f"page {e['id']} line {k}: not the pixels of {text!r}"


def typed(disc, a, first):
    """[(page, [cells typed on each line])] of the script at a, following its page changes; and its other tokens."""
    out, rest, n = [(first, [])], [], 0
    while True:
        c = disc.at(a, 1)[0]
        if 0x10 < c < 0xF7:
            raise ValueError(f"script at {a:08X}: {c:02X} is no code")
        size = 1 + textmap.SCRIPT_ARGS.get(c, 0)
        if c <= 0x10:
            n += c
        elif c == 0xFE:
            out[-1][1].append(n)
            n = 0
        else:
            rest.append(disc.at(a, size))
            if c == 0xFB:
                out.append((disc.u32(textmap.CHAIN + 4 * disc.at(a + 1, 1)[0]), []))
        if c == 0xFF:
            return out, rest
        a += size


def subsequence(short, long):
    it = iter(long)
    return all(t in it for t in short)


def check_scripts(old, new):
    """Every typing script types its English lines to the end and keeps the original's voices, waits and calls."""
    now = scripts_now(new)
    rows = {a: [story.cells(r) for r in lines] for a, lines in english().items()}
    part = {int(e["id"], 16) for e in entries() if "|" in e["en"]}  # one lead hears the whole call, the others less
    whole = collections.Counter()
    for e in entries():
        first = int(e["id"], 16)
        for s in e["scripts"]:
            a = now[int(s, 16)]
            if a is None:
                continue  # check_pointers reports it
            try:
                got, rest = typed(new, a, first)
            except ValueError as err:
                yield str(err)
                continue
            if not subsequence(typed(old, int(s, 16), first)[1], rest):
                yield f"script {s}: a voice, wait or call is gone"
            for p, cells in got:
                if cells == rows[p]:
                    whole[p] += 1
                elif cells and not (p in part and subsequence(cells, rows[p])):
                    yield f"script {s}: types {cells} on page {p:08X}, the lines need {rows[p]}"
        if e["scripts"] and not whole[first]:
            yield f"page {e['id']}: no script types all of it"
    for p, counts in textmap.LINE_COUNTS.items():
        got = [new.at(a, 1)[0] for a in counts]
        if got[:len(rows[p])] != rows[p] or any(c != 1 for c in got[len(rows[p]):]):
            yield f"page {p:08X}: line counts {got}, the lines need {rows[p]}"


# ---- menus and pictures ----

def picture(ids, sheet):
    """The phrase that the sprites of a word show: 16 pixel rows of palette indices."""
    out = np.zeros((16, 16 * len(ids)), np.uint8)
    for k, i in enumerate(ids):
        if i:
            texture, u, v, w, h = spawn.anims()[i]
            if texture != menus.KANA:
                raise ValueError(f"sprite {i} is not from the letter sheet")
            out[:h, 16 * k:16 * k + w] = sheet[v:v + h, u:u + w]
    return out


def check_menus(old, new):
    """Every menu word leads to the pixels of its English in the sheet its screen loads; nothing else moved."""
    sheets, todo = [], collections.defaultdict(dict)
    for name, record, number, _, loads in menus.SHEETS:
        w, h, _, px = tex.load(new.tree / name)
        sheets.append(np.frombuffer(px, np.uint8).reshape(h, w))
        path = new.file(new.u32(menus.TEXTURES + 12 * record))
        if path != new.tree / name:
            yield f"texture record {record} names {path.name}, not {name}"
        for a in loads:
            if new.at(a, 1)[0] != number:
                yield f"{a:08X}: this screen does not load {name}"
    replaced, stays = set(), collections.defaultdict(set)
    w, h, _, px = tex.load(old.tree / menus.SHEETS[0][0])
    kana = np.frombuffer(px, np.uint8).reshape(h, w)
    for e in menus.load():
        text = e["en"]
        if ":" in e["id"]:
            a, first = e["id"].split(":")
            if e["place"] == "original":
                stays[int(a, 16)].add(int(first))
                if text.replace(" ", "") != unicodedata.normalize("NFKC", e["jp"]).replace(" ", ""):
                    yield f"{e['id']}: keeps the original's letters, but its English is {text!r}"
            else:
                todo[int(a, 16)][int(first)] = e
            continue
        w = int(e["id"][1:])
        replaced.add(w)
        if e["place"] == "letters":
            got = "".join(" " if i == 0 else spawn.letters().get(i, "?") for i in new.word(w))
            if unicodedata.normalize("NFKC", got) != text:
                yield f"{e['id']}: shows {got!r}, not {text!r}"
            xs = [new.s16(menus.TRIES_X), new.s16(menus.TRIES_X + 12)]
            if xs != [e["x"] - 24, e["x"]]:
                yield f"{e['id']}: the number and the word are at x {xs}, not {[e['x'] - 24, e['x']]}"
            continue
        x, shift = menus.place(e, text)
        yield from phrase(e, new.word(w), sheets, shift)
        if e["id"] == "w020" and new.at(menus.HEADING_Y, 4) != struct.pack("<HH", menus.row(e), 0x3406):
            yield "w020: the instruction for its y is not as planned"
        if e["place"] == "name" and new.s16(screens.NAMES_X + 2 * (w - 21)) != x:
            yield f"{e['id']}: not in the middle of its portrait"
    for a, recs in spawn.lists():
        if exe_.PALETTES <= a < exe_.PALETTES + 128:
            continue  # a chance match: the text palettes
        runs = {r[0]: r for r in screens.lines(recs)}
        gone = {i for first in todo[a] for i in runs[first]}
        same = {i for first in stays[a] for i in runs[first]}
        if a != screens.UNUSED and set(runs) - set(todo[a]) - stays[a]:
            yield f"list {a:08X}: Japanese lines at records {sorted(set(runs) - set(todo[a]) - stays[a])} have no English"
        for i, (at, rid, *_) in enumerate(recs):
            now, was = new.at(at, 12), old.at(at, 12)
            if i in todo[a]:
                e = todo[a][i]
                got, x, y = struct.unpack_from("<Hhh", now)
                if not spawn.is_word(got) or (x, y) != (menus.place(e, e["en"])[0], menus.row(e)) or now[6:] != was[6:]:
                    yield f"{e['id']}: its record is {now.hex()}"
                else:
                    yield from phrase(e, new.word(got & 0x3FFF), sheets, 0)
            elif i in gone:
                if struct.unpack_from("<h", now)[0] != -2:
                    yield f"list {a:08X}: record {i} still draws part of a replaced line"
            elif at in textmap.CREDITS_X:
                if now != was[:2] + struct.pack("<h", textmap.CREDITS_X[at]) + was[4:]:
                    yield f"list {a:08X}: the credits page of record {i} is not moved as planned"
            elif now != was and not tries(at):
                yield f"list {a:08X}: record {i} is no text, but changed"
            elif spawn.is_word(rid) and rid != -2 and a != screens.UNUSED:
                w = rid & 0x3FFF
                if i in same:  # other cells of the new sheet, the same pixels
                    yield from same_letters(f"word {w}", old.word(w), new.word(w), kana, sheets[0])
                elif w not in replaced and new.word(w) != old.word(w):
                    yield f"word {w}, kept in list {a:08X}, changed"
    for k in range(textmap.SLOT_RECORDS):
        rid = struct.unpack("<h", old.at(textmap.SLOT_ROW + 8 * k, 2))[0]
        if new.at(textmap.SLOT_ROW + 8 * k, 8) != old.at(textmap.SLOT_ROW + 8 * k, 8):
            yield f"the save list's record {k} changed"
        if spawn.is_word(rid) and rid != -2 and new.word(rid & 0x3FFF) != old.word(rid & 0x3FFF):
            yield f"word {rid & 0x3FFF} of the save list changed"
    for w in (35, 36, 37, 108):  # drawn by code, English already
        if new.word(w) != old.word(w):
            yield f"word {w} changed"
    title = next(e for e in json.loads(menus.MENU.read_text(encoding="utf-8")) if e["id"] == "card_title")["en"]
    got = new.at(textmap.CARD_TITLE, 2 * textmap.CARD_CHARS).decode("cp932")
    if unicodedata.normalize("NFKC", got).rstrip() != title:
        yield f"memory card title: {got.rstrip()!r}, not {title!r}"


def tries(at):
    """The two records under CONTINUE whose x moves (menus.TRIES_X)."""
    return at + 2 in (menus.TRIES_X, menus.TRIES_X + 12)


def same_letters(name, was, now, old_sheet, new_sheet):
    def pixels(i, sheet):
        texture, u, v, w, h = spawn.anims()[i]
        px = np.zeros((16, 16), np.uint8)
        px[:h, :w] = sheet[v:v + h, u:u + w]
        return px
    if len(was) != len(now):
        yield f"{name}: {len(now)} letters, the original has {len(was)}"
        return
    for i, j in zip(was, now):
        kana = i and spawn.anims()[i][0] == menus.KANA
        if (i != j) if not kana else not j or spawn.anims()[j][0] != menus.KANA or not np.array_equal(
                pixels(i, old_sheet), pixels(j, new_sheet)):
            yield f"{name}: letter {i:X} became {j:X}, which looks different"


def phrase(e, ids, sheets, shift):
    want = font.menu(e["en"], e["bold"], shift)
    try:
        got = picture(ids, sheets[menus.sheet_of(e)])
    except (ValueError, KeyError) as err:
        yield f"{e['id']}: {err}"
        return
    if not np.array_equal(got, want):
        yield f"{e['id']}: not the pixels of {e['en']!r}"


def check_pictures(old, new):
    for name in gfx.TEXTURES:
        mask, px = gfx.edit(name)
        if not np.array_equal(gfx.load(name, new.tree), np.where(mask, px, gfx.load(name, old.tree))):
            yield f"picture {name}: not the original with gfx/{name}.png over it"
    for a, (was, now) in gfx.FRAMES.items():
        if (old.at(a, 8).hex(), new.at(a, 8).hex()) != (was, now):
            yield f"picture cell {a:08X} is not moved as planned"


def check_japanese(new):
    """No Shift-JIS is left in the code and data but the card title, which is English in full-width letters (check_menus).
    Behind textmap.HI are only pictures and the free area, whose pixels the other checks compare."""
    exe, title = bytearray(new.exe[:textmap.HI - BASE]), textmap.CARD_TITLE - BASE
    exe[title:title + 2 * textmap.CARD_CHARS] = bytes(2 * textmap.CARD_CHARS)
    for m in textmap.SJIS.finditer(exe):
        text = m.group().decode("cp932", "replace").strip("\u3000")  # blanks pad the title far past its field
        if text:
            yield f"{m.start() + BASE:08X}: Shift-JIS text {text!r}"


# ---- all of it ----

class Built:
    """The original and the English disc, both built and unpacked fresh in folder."""

    def __init__(self, folder):
        got = []
        (folder / "old").mkdir()
        (folder / "new").mkdir()
        with ThreadPoolExecutor(2) as pool:
            old = pool.submit(build.unpack, build.ROM, folder / "old")
            image = build.make(folder / "en.bin", [lambda tree: got.append(build.english(tree))])
            self.sha1 = build.sha1(image)
            self.new = Disc(build.unpack(image, folder / "new"))
            self.old = Disc(old.result())
        self.writes = got[0].writes
        self.asm = asm_bytes(len(self.old.exe), folder)

    def exe_problems(self, exe=None):
        """Problems of the EXE and all texts; exe: other bytes in place of the built EXE (the tests break it)."""
        new = Disc(self.new.tree, exe) if exe else self.new
        yield from check_exe(self.old, new, self.writes, self.asm)
        yield from check_pointers(self.old, new)
        yield from check_pages(new)
        yield from check_scripts(self.old, new)
        yield from check_menus(self.old, new)
        yield from check_japanese(new)

    def problems(self):
        yield from check_files(self.old, self.new)
        yield from self.exe_problems()
        yield from check_pictures(self.old, self.new)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", type=Path, help="a disc built before: a problem unless it is the very disc checked here")
    image = ap.parse_args().image
    build.check_rom.check()
    with build.workdir() as folder:
        b = Built(folder)
        bad = list(b.problems())
        if image and (not image.exists() or build.sha1(image) != b.sha1):
            bad.append(f"{image} is not the disc this repo builds now ({b.sha1})")
        for p in bad[:60]:
            print("PROBLEM", p)
        moved = sum(a != s for s, a in scripts_now(b.new).items())
        print(f"insert check {'FAILED: ' + str(len(bad)) + ' problems' if bad else 'ok'}: {len(changing(b.new))} files changed, "
              f"{len(b.writes)} writes in the EXE, {len(entries())} pages, {len(script_refs())} scripts ({moved} moved), "
              f"{len(menus.load())} menu phrases; sha1 {b.sha1}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
