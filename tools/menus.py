"""English menus and system messages: phrases drawn as pictures into three letter sheets (docs/re/text.md, encoding B).

The game shows a word as a row of 16 px sprites cut from the 16 x 16 cells of TEX2/KANA.TEX. The build draws every
English phrase over as many cells as it needs, makes a word of those cells and puts it in the sprite list in place of
the original's words. One sheet can't hold all phrases, so some screens load another one into the same place in VRAM,
through a texture slot the game left unused. The files of sheets 2 and 3 are on the disc but nothing loads them (the
game shows the copies inside the EXE).
"""
import collections
import json
import re
import struct
from pathlib import Path

import numpy as np

import font
import screens
import spawn
import textmap
from exe import SHEET3

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "script/11_screens.json"
MENU = ROOT / "script/10_menu.json"
FIRST = 0xF8                     # animation of the sheet's first cell
COLS = 15                        # of the sheet's 16 x 16 cells the last column and row are 1 px short: not used
CELLS = COLS * COLS
TEXTURES, KANA = 0x80075B54, 68  # 12-byte records {name, VRAM page, u, v, 8bpp, 0..}
# file, the texture record that names it, what replaces the byte 68 in texture lists, what it holds, those bytes.
# Record 69 was empty and has the place of 68. Record 26's place belongs to the backgrounds: only its name, which
# leads nowhere on the disc, is taken, and tools/asm/text.asm loads "texture 190" from it.
SHEETS = (("TEX2/KANA.TEX", KANA, KANA, "title, main menu, options, how-to menu", ()),
          ("END/EDLI.TEX", 69, 69, "save, load, memory card", (0x8007B034, 0x8007B21D, 0x8007B419)),
          ("CHARA3/P_KAO.TEX", SHEET3, 190, "character select, after the credits, last save",
           (0x80079459, 0x80079CA1, 0x80079EC1, 0x8007B49C)))
STRINGS = range(0x800766F0, 0x80076D78)
TRIES_X = 0x80065786             # s16 x of the number in the "continues left" list; the next record is the word


def load():
    return json.loads(FILE.read_text(encoding="utf-8"))


def sheet_of(entry):
    """Index into SHEETS of the sheet on screen where the entry shows."""
    if entry["id"][0] == "w":
        return 1 if entry["id"] in ("w110", "w127") else 2
    a = int(entry["id"].split(":")[0], 16)
    if a == screens.END_LIST or 0x80079CDC <= a <= 0x80079FEC or a >= 0x8007B4A4:
        return 2
    return int(a >= 0x8007B024)


def text_of(entry):
    """The English, or a short id while there is none."""
    if entry["en"]:
        return entry["en"]
    if entry["place"] == "letters":
        return "LEFT"
    return entry["id"][4:] if ":" in entry["id"] else entry["id"]


def place(entry, text):
    """(x of the first sprite, pixels of space in front of the phrase)."""
    x, w = entry["x"], font.width(text, entry["bold"])
    if entry["place"] == "name":
        return x - w // 2 - font.LEFT, 0
    if entry["place"] == "center":
        left = screens.CENTER - w // 2 - font.LEFT
        return (left, 0) if ":" in entry["id"] else (x, left - x)  # code draws the word: its x stays
    return x, 0


def check(entry, text):
    w = font.width(text, entry["bold"])
    if w > entry["max"]:
        raise ValueError(f"{entry['id']}: {text!r} is {w} px, {entry['max']} fit")


class Sheet:
    """A 256 x 256 letter sheet being filled. Equal cells are stored once, empty ones not at all."""

    def __init__(self, name):
        self.name, self.px, self.known = name, np.zeros((256, 256), np.uint8), {}

    def add(self, text, bold, shift):
        """The animation ids of the phrase, 0 for an empty cell."""
        pic, out = font.menu(text, bold, shift), []
        for x in range(0, pic.shape[1], 16):
            cell = pic[:, x:x + 16]
            key = cell.tobytes()
            if not cell.any():
                out.append(0)
                continue
            if key not in self.known:
                n = len(self.known)
                if n == CELLS:
                    raise ValueError(f"{self.name} is full at {text!r}")
                row, col = divmod(n, COLS)
                self.known[key] = FIRST + 16 * row + col
                self.px[16 * row:16 * row + 16, 16 * col:16 * col + 16] = cell
            out.append(self.known[key])
        return tuple(out)

    def tex(self):
        head = struct.pack("<4I", 256, 0, 256, 0)
        return head + (self.px[:, ::2] | self.px[:, 1::2] << 4).astype(np.uint8).tobytes()


def word_of(record):
    """Word number of a sprite list record, or None."""
    return record[1] & 0x3FFF if record[1] != -2 and spawn.is_word(record[1]) else None


def letter_ids(entry, text):
    """Ids of the menu font's own letters, for a screen where no letter sheet is loaded."""
    if not re.fullmatch("[A-Z ]{1,4}", text):
        raise ValueError(f"{entry['id']}: {text!r}, want up to four of A-Z")
    code = {" ": 0}
    for i, c in spawn.letters().items():
        if spawn.anims()[i][0] == spawn.TEX_MENU and "Ａ" <= c <= "Ｚ":
            code.setdefault(chr(ord(c) - 0xFEE0), i)
    return tuple(code[c] for c in text)


def insert(tree, exe, texts=None):
    """Write the sheets, the word table and the sprite lists. texts: entry id -> English. Returns cells used by sheet."""
    entries = load()
    texts = texts or {e["id"]: text_of(e) for e in entries}
    sheets = [Sheet(s[0]) for s in SHEETS]
    lists = dict(spawn.lists())
    by_list = collections.defaultdict(list)
    new = {}                     # word number -> ids
    for e in entries:
        text = texts[e["id"]]
        if ":" in e["id"]:
            a, first = e["id"].split(":")
            by_list[int(a, 16)].append((int(first), e))
            continue
        w = int(e["id"][1:])
        if e["place"] == "letters":
            new[w] = letter_ids(e, text)
            exe.write(TRIES_X, struct.pack("<h", e["x"] - 24), "x of the number of continues left")
            exe.write(TRIES_X + 12, struct.pack("<h", e["x"]), "x of the word behind it")
            continue
        check(e, text)
        x, shift = place(e, text)
        new[w] = sheets[sheet_of(e)].add(text, e["bold"], shift)
        if e["place"] == "name":
            exe.write(screens.NAMES_X + 2 * (w - 21), struct.pack("<h", x), f"x of {e['id']}")

    # the lines each list replaces: first record -> its records
    runs = {a: {r[0]: r for r in screens.lines(lists[a])} for a in by_list}
    slot_row = [struct.unpack_from("<h", exe.old, textmap.SLOT_ROW - textmap.BASE + 8 * k)[0]
                for k in range(textmap.SLOT_RECORDS)]
    kept = {35, 36, 37, 66, 67, 68, 69, 108} | {r & 0x3FFF for r in slot_row if spawn.is_word(r)}
    for a, recs in lists.items():
        gone = {i for first, _ in by_list.get(a, []) for i in runs[a][first]}
        kept |= {word_of(r) for i, r in enumerate(recs) if i not in gone} - {None}
    kept -= set(new)
    free = [w for w in range(spawn.WORDS) if w not in kept and w not in new]
    made = {}
    for a, todo in by_list.items():
        for first, e in todo:
            text = texts[e["id"]]
            check(e, text)
            x, _ = place(e, text)
            ids = sheets[sheet_of(e)].add(text, e["bold"], 0)
            if ids not in made:
                if not free:
                    raise ValueError("the word table is full")
                made[ids] = free.pop(0)
                new[made[ids]] = ids
            for i in runs[a][first]:
                if i == first:
                    exe.write(lists[a][i][0], struct.pack("<Hhh", 0x8000 | made[ids], x, e["y"]), e["id"])
                else:
                    exe.write(lists[a][i][0], struct.pack("<h", -2), f"rest of {e['id']}")
    word_table(exe, {**{w: tuple(spawn.words()[w][1]) for w in kept}, **new})

    for k, (name, record, number, _, loads) in enumerate(SHEETS):
        (Path(tree) / name).write_bytes(sheets[k].tex())
        if k:
            path = exe.add(("\\" + name.replace("/", "\\") + ";1\0").encode(), f"name of {name}")
            exe.write(TEXTURES + 12 * record, struct.pack("<I", path), f"name in texture record {record}")
        for a in loads:
            if exe.old[a - textmap.BASE] != KANA:
                raise ValueError(f"{a:08X} does not load the letter sheet")
            exe.write(a, bytes([number]), f"{name} for a screen")
    title = next(e for e in json.loads(MENU.read_text(encoding="utf-8")) if e["id"] == "card_title")
    if title["en"]:
        exe.write(textmap.CARD_TITLE, card_title(title["en"]), "memory card title")
    return {s.name: len(s.known) for s in sheets}


def drawn(texts):
    """entry id -> [text, bold, x, y] of the picture on screen, for the QA tools."""
    out = {}
    for e in load():
        if e["place"] != "letters":
            x, shift = place(e, texts[e["id"]])
            out[e["id"]] = [texts[e["id"]], e["bold"], x + shift, e["y"]]
    return out


def word_table(exe, words):
    """The strings (the table's old space first, then the free area) and the table. An unused number gets an empty one."""
    body, at = bytearray(), {}
    for ids in dict.fromkeys(words.get(w, ()) for w in range(spawn.WORDS)):
        data = struct.pack(f"<{len(ids) + 1}H", *ids, 0xFFFF)
        if STRINGS.start + len(body) + len(data) <= STRINGS.stop:
            at[ids] = STRINGS.start + len(body)
            body += data
        else:
            at[ids] = exe.add(data, "menu word", 2)
    exe.write(STRINGS.start, bytes(body), "menu words")
    exe.write(spawn.WORD_TABLE, struct.pack(f"<{spawn.WORDS}I", *(at[words.get(w, ())] for w in range(spawn.WORDS))),
              "word table")


def card_title(text):
    wide = "".join("　" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in text)
    if len(wide) > textmap.CARD_CHARS:
        raise ValueError(f"card title {text!r}: {textmap.CARD_CHARS} characters at most")
    return wide.ljust(textmap.CARD_CHARS, "　").encode("cp932")
