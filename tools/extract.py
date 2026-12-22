"""The game's text <-> script/*.json (format: docs/script-format.md).

usage: python -X utf8 tools/extract.py            write the script files that do not exist yet
       python -X utf8 tools/extract.py --force    rewrite them all from the disc; "en" and "notes" already there are kept
       python -X utf8 tools/extract.py --check    phase-4 check: script/ alone gives back the original bytes of every
                                                  .KNJ file, page, typing script, menu word, word list and the card
                                                  title, and covers every text range (tools/textmap.py)
--check reads the disc copy in work/disc/tree (unpacked first if missing) and only the "jp" side of script/.
"""
import argparse
import collections
import json
import re
import struct
import sys
from pathlib import Path

import krom
import pages
import recon_check
import screens
import spawn
import textmap

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
LEADS = ["Haruto", "Mutsuki", "Kazumi"]
FOES = ["Nino-kun", "Kagamiko", "Giant-kun", "Hanako-san", "Red Mantle", "Blue Hanten Nee-san"]
LAST = ["Treasury Committee", "Yamiko", "the Chairman"]
RIVALS = [["Kazumi", "Mutsuki"], ["Kazumi", "Haruto"], ["Haruto", "Mutsuki"]]  # each lead's stages 18-20, 21-23
STAMPS = {0xFC: "♥", 0xFD: "遥"}  # glyphs a page record draws over one cell of a line; "under" keeps what was there
SHEETS = {"kana": spawn.TEX_KANA, "menu": spawn.TEX_MENU, "pad": spawn.TEX_PAD}
PICTURE_WORDS = recon_check.CLEAR_WORDS
KEPT = ("en", "notes")
WORDS_BY_CODE = {108: "demo play", 20: "versus character select", 110: "save", 127: "save",
                 **{w: "versus character select, names" for w in range(21, 33)},
                 **{w: "the 2P-mode message after a cleared story, by difficulty" for w in range(115, 121)}}
# Sprite lists from this address on: the screen, with its scene:step (tools/scenes.py; docs/re/scenes.md).
SCREENS = [(0x80065784, "match: tries left"), (0x80076464, "options, 0C"), (0x80076578, "how-to menu, 1F"),
           (0x80076F80, "options: what each button does, 0C"), (0x80077990, "match start, 0E"),
           (0x800783F4, "loading, 1C"), (0x80079460, "after the credits, 1B:31"), (0x80079980, "main menu, 1E:5"),
           (0x800799E4, "main menu: the two 2P screen layouts, 1E:A"), (0x80079A24, "main menu: 2P mode, 1E:F"),
           (0x80079A64, "unused menu: story mode or practice"), (0x80079B54, "main menu: heading, 1E:4"),
           (0x80079B9C, "versus: ready? 20:D"), (0x80079BEC, "versus: level, 20:9"), (0x80079CDC, "versus: heading, 20:8"),
           (0x80079D40, "versus: heading, 20:C"), (0x80079E18, "story: level, 24:9"),
           (0x80079E4C, "story: ready? 24:F, and TRY AGAIN? 27:3"), (0x80079ED0, "story: character select, 24:1"),
           (0x80079FD0, "story: heading, 24:7"), (0x80079FEC, "story: heading, 24:D"), (0x8007A080, "title"),
           (0x8007AEBC, "after a lost match"), (0x8007B024, "save, 2B and 30"), (0x8007B22C, "load, 2C"),
           (0x8007B290, "memory card message, 2D"), (0x8007B428, "loading before versus, 2F"),
           (0x8007B4A4, "last save of a cleared story, 33")]


# ---- decode ----

def rows_of(recs):
    """Page records -> ({row: text} as the screen shows it, the characters under the stamps)."""
    rows, under = {}, ""
    for f, line, n, dest in recs:
        if f < pages.KNJS:
            for k in range(n):
                rows[dest + k] = pages.files()[f][2][line + k]
    for f, _, col, row in recs:
        if f in STAMPS:
            t = rows[row].ljust(krom.COLS, "　")
            under += t[col]
            rows[row] = (t[:col] + STAMPS[f] + t[col + 1:]).rstrip("　")
    return rows, under


def ref_list(a, at=(0, -1)):
    """Pointers and code that hold the address; a page can also start one byte into a struct (hence -1)."""
    return [f"{x:08X}" for d in at for x in pages.refs().get(a + d, [])]


def dialogue(addr, scene, speaker, hint=""):
    """The entry of the page at addr."""
    recs = dict(pages.pages())[addr]
    rows, under = rows_of(recs)
    entry = {"id": f"{addr:08X}", "scene": scene, "speaker": speaker,
             "jp": "\n".join(rows.get(r, "") for r in range(max(rows) + 1)), "en": "", "notes": "", "hint": hint}
    if under:
        entry["under"] = under
    shown = typings().get(addr, [])
    if shown:
        entry["boxes"] = max(([len(b["lines"]) for b in boxes] for _, boxes in shown), key=sum)
        voices = [" ".join(f"{g:02X}-{c:X}" for b in boxes for g, c in b["voice"]) for _, boxes in shown]
        entry["voice"] = voices if any(voices) else []
    entry["max"], entry["lines"] = (224, 3) if shown else strip(addr, scene)
    entry["scripts"] = {f"{s:08X}": textmap.script(s).hex() for s in textmap.page_scripts().get(addr, [])}
    entry["records"] = " ".join(bytes(r).hex() for r in recs)
    entry["refs"] = ref_list(addr)
    return entry


def strip(addr, scene):
    """(pixels in a line, lines) of a page shown whole, as one picture. Measured with the marker build (docs/boxes.tsv);
    in the credits the picture's place is in the sprite list just before the page: sprite 234 or 556, x, y."""
    if addr in textmap.LINE_COUNTS:
        return 238, len(textmap.LINE_COUNTS[addr])
    if scene.startswith("opening"):
        return 240, 16
    if "profile" in scene:
        return 174, 13
    if scene != "credits":
        return 224, 3
    a = next(a for a in range((addr - 12) & ~3, addr - 0x60, -4) if spawn.u16(a) in (234, 556) and spawn.u16(a + 10) == 1)
    x, y = spawn.u16(a + 2), spawn.u16(a + 4)
    return min(screens.MARGIN - x, 254) - 2, (232 - y) // 16


def typings():
    """page -> [(script address, boxes)], chained pages under their own address."""
    out = collections.defaultdict(list)
    for page, ss in textmap.page_scripts().items():
        for s in ss:
            for p, boxes in textmap.typed(page, s):
                out[p].append((s, boxes))
    return out


def chained(addr):
    """[addr, then the pages its script goes on with]."""
    out = [addr]
    for s in textmap.page_scripts().get(addr, []):
        out += [p for p, _ in textmap.typed(addr, s)[1:] if p not in out]
    return out


def pair(table, n):
    return spawn.u32(table + 8 * n)


def story():
    """file name -> entries, in story order. Table addresses: docs/re/scenes.md."""
    out = collections.defaultdict(list)

    def add(name, addr, scene, speaker, hint=""):
        for k, p in enumerate(chained(addr)):
            out[name].append(dialogue(p, scene, speaker, hint if not k else f"goes on from {addr:08X}"))

    for k, a in enumerate((0x80079798, 0x8007975C, 0x80079928, 0x8007994C)):
        add("01_opening", a, f"opening crawl, part {k + 1}", "narrator", "" if a not in textmap.LINE_COUNTS else
            "no crawl: lines 1-3 appear one by one with the portraits of Haruto, Mutsuki and Kazumi, then lines 4-7 below")
    for n, lead in enumerate(LEADS):
        add("02_intro", pair(0x80078CA8, n), f"{lead}'s story begins", lead)
    for foe in range(11):
        for n, lead in enumerate(LEADS):
            who = FOES[foe] if foe < 6 else RIVALS[n][foe - 6] if foe < 8 else LAST[foe - 8]
            add("03_talk", pair(0x80078AB8, foe * 3 + n), f"before the match: {who} to {lead}", who,
                f"he never speaks; the lines in brackets are {lead}'s thoughts" if foe == 2 else "")
            if foe == 3 and n == 2:
                add("03_talk", 0x80078D2C, "before the match: Hanako-san's extra call", "Hanako-san",
                    "line 2 is typed for Mutsuki only")
    for n, lead in enumerate(LEADS):
        for foe in range(10):
            who = FOES[foe] if foe < 6 else RIVALS[n][foe - 6] if foe < 8 else LAST[foe - 8]
            add("04_win", pair(0x8007A46C + n * 0x50, foe), f"after the match: {lead} has beaten {who}", lead)
    for table, scene, who in ((0x8007A768, "all seven badges collected", ""), (0x8007A7C0, "a bright light", ""),
                              (0x8007A8D8, "easy ending: looking at the photo a year later", "")):
        for n, lead in enumerate(LEADS):
            add("05_ending", pair(table, n), f"{scene}, {lead}'s story", who or lead)
    add("05_ending", 0x8007A994, "normal and hard ending: the wish comes true", "the Chairman")
    add("05_ending", 0x8007A9C4, "normal and hard ending: what is going on?", "the lead",
        "one page for all three leads, each with their own voice clip: write it so that it fits all three")
    for table, scene, who in ((0x8007AA9C, "hard and normal ending: the Chairman's secret", "the Chairman"),
                              (0x8007AB2C, "hard and normal ending: so much for my wish", ""),
                              (0x8007ACE0, "epilogue: a consolation", "the Chairman"),
                              (0x8007AD2C, "epilogue: the answer", ""), (0x8007AE94, "epilogue", "")):
        for n, lead in enumerate(LEADS):
            note = "the original never types the last line" if pair(table, n) == 0x8007AAB4 else ""
            add("05_ending", pair(table, n), f"{scene}, {lead}'s story", who or lead, note)
    demos = ((0x8007BE78, 0x8007C038, "A, the basics", "Nino-kun"), (0x8007C038, 0x8007C198, "B, force", "Kagamiko"),
             (0x8007C198, 0x8007C2C4, "C, items", "Hanako-san"), (0x8007C2C4, 0x8007C614, "D, techniques", "Nino-kun"),
             (0x8007C614, 0x8007C7D8, "E, chains", "Kagamiko"), (0x8007C7D8, 0x8007C8C0, "F, 2P mode", "Hanako-san"))
    for lo, hi, scene, who in demos:
        for a, _ in pages.pages():
            if lo <= a < hi:
                add("06_howto", a, f"how-to demo {scene}", who)
    for base, lead in ((0x8007B52C, "Haruto"), (0x8007B598, "Mutsuki"), (0x8007B5F8, "Kazumi")):
        mine = [a for a, _ in pages.pages() if base <= a < base + 0x30]
        for k, a in enumerate(mine):
            add("07_profiles", a, f"{lead}'s profile, page {k + 1}", "narrator")
    for a, _ in pages.pages():
        if 0x80078F00 <= a < 0x80079460:
            add("08_credits", a, "credits", "credits")
    add("09_unused", 0x800654BC, "never shown", "Kazumi", "page 0 of the FB pages: no typing script asks for it")
    return out


def word_sheet(ids):
    used = {spawn.anims()[i][0] for i in ids if i}
    return next((s for s, t in SHEETS.items() if used == {t}), None)


def screen(a):
    return [name for lo, name in SCREENS if lo <= a][-1]


def menu():
    """Words of the word table, then the loose letters of the sprite lists, then the card title."""
    where = collections.defaultdict(list)
    loose = []
    for a, recs in spawn.lists():
        if not spawn.text(recs):
            continue
        run = []
        for _, rid, x, y, *_ in recs:
            if rid == -2:
                continue
            if spawn.is_word(rid):
                where[rid & 0x3FFF].append(f"{screen(a)} ({a:08X}) at {x},{y}")
            elif spawn.letters().get(rid, "☆") != "☆":
                if run and run[-1][2] == y and x - run[-1][1] == 16:
                    run.append((rid, x, y))
                else:
                    run = [(rid, x, y)]
                    loose.append((a, run))
    for k in range(textmap.SLOT_RECORDS):
        rid, x, _, _ = struct.unpack_from("<4h", pages.exe(), textmap.SLOT_ROW - pages.BASE + 8 * k)
        if spawn.is_word(rid):
            where[rid & 0x3FFF].append(f"save and load: a save slot ({textmap.SLOT_ROW:08X}) at {x}")
    for w in (36, 37):
        where[w].append("save and load: a save slot, by difficulty")
    for w, name in WORDS_BY_CODE.items():
        where[w].append(f"{name} (drawn by code)")
    out = []
    for w, (p, ids) in enumerate(spawn.words()):
        if not p:
            continue
        hint = "" if where[w] else "in no list and drawn by no code found: probably unused"
        e = {"id": f"w{w:03d}", "address": f"{p:08X}", "where": where[w], "jp": spawn.word_text(ids), "hint": hint,
             "sheet": word_sheet(ids)}
        if w in PICTURE_WORDS:
            e.update(jp="", sheet="picture", ids=ids, hint="a ready-made English picture: " +
                     {67: "EASY", 68: "NORMAL", 69: "HARD"}[w] + " CLEAR")
        elif encode_word(e) != struct.pack(f"<{len(ids) + 1}H", *ids, 0xFFFF):
            e["ids"] = ids  # a letter the sheet has twice, and this word uses the second drawing
        out.append(e)
    for a, run in loose:
        text = "".join(spawn.letters()[i] for i, _, _ in run)
        out.append({"id": f"s{a:08X}_{run[0][1]}_{run[0][2]}", "address": f"{a:08X}",
                    "where": [f"{screen(a)} ({a:08X}) at {run[0][1]},{run[0][2]}"], "jp": text,
                    "hint": "single sprites of the list, not a word"})
    o = textmap.CARD_TITLE - pages.BASE
    out.append({"id": "card_title", "address": f"{textmap.CARD_TITLE:08X}", "where": ["the console's memory card screen"],
                "jp": pages.exe()[o:o + 2 * textmap.CARD_CHARS].decode("cp932").rstrip("　"), "en": "",
                "notes": "", "hint": "Shift-JIS, full-width characters only, 32 at most"})
    return out


def word_lists():
    """Every sprite list with words or letters: records "what x y slot depth attr"; w010 = word 10, 115 = one sprite."""
    out = []
    for a, recs in spawn.lists():
        if spawn.text(recs):
            out.append({"id": f"{a:08X}", "screen": screen(a), "text": [t for _, _, t in spawn.text(recs)],
                        "records": [record_text(r[1:]) for r in recs], "refs": ref_list(a, (0, 2, 4))})
    o = textmap.SLOT_ROW - pages.BASE
    rows = struct.iter_unpack("<4h", pages.exe()[o:o + 8 * textmap.SLOT_RECORDS])
    out.append({"id": f"{textmap.SLOT_ROW:08X}", "screen": "save and load: one save slot; what x slot depth",
                "text": [], "records": [record_text(r) for r in rows], "refs": ref_list(textmap.SLOT_ROW, (0, 2, 4))})
    return out


def record_text(r):
    word = r[0] != -2 and spawn.is_word(r[0])
    return " ".join([f"w{r[0] & 0x3FFF:03d}" if word else str(r[0]), *map(str, r[1:])])


def knj_files():
    return sorted(pages.TREE.glob("MSG*/*.KNJ"), key=lambda p: (p.parent.name, p.name))


def unused(files):
    """.KNJ file -> size, EXE copy, and the lines that no page shows."""
    index = {path: i for i, (_, path, _) in pages.files().items() if path}
    shown = collections.defaultdict(set)
    for entries in files.values():
        for e in entries:
            for f, line, n, _ in records(e):
                if f < pages.KNJS:
                    shown[f] |= {line + k for k in range(n)}
    out = {}
    for p in knj_files():
        data, i = p.read_bytes(), index.get(p)
        at = pages.exe().find(data) if i in pages.EMBEDDED else -1
        lines = [t.rstrip("　") for t, _ in krom.lines(data)]
        out[p.relative_to(pages.TREE).as_posix()] = {
            "file": i, "cells": len(data) // krom.CELL, "exe": f"{at + pages.BASE:08X}" if at >= 0 else None,
            "unused": {str(k): t for k, t in enumerate(lines) if t and k not in shown[i]}}
    return out


def build():
    """file name -> JSON content of script/."""
    files = dict(story())
    files["10_menu"] = menu()
    files["11_screens"] = screens.entries(screen)
    files["lists"] = word_lists()
    files["knj"] = unused({k: v for k, v in files.items() if k[:2] < "10"})
    return files


# ---- encode ----

def records(entry):
    return [tuple(bytes.fromhex(r)) for r in entry["records"].split()]


def encode_line(text, cells=krom.COLS):
    font = {**krom.font(), **{c: bytes.fromhex(h) for c, h in krom.EXTRA.items()}}
    return b"".join(font[c] for c in text.ljust(krom.COLS, "　"))[:cells * krom.CELL]


def encode_word(entry):
    ids = entry.get("ids")
    if ids and entry["sheet"] != "picture" and spawn.word_text(ids) != entry["jp"]:
        raise ValueError(f"{entry['id']}: ids spell {spawn.word_text(ids)}, jp is {entry['jp']}")
    if not ids:
        code = {}
        for i, c in spawn.letters().items():
            if spawn.anims()[i][0] == SHEETS.get(entry["sheet"]):
                code.setdefault(c, i)
        code["　"] = 0
        ids = [code[c] for c in entry["jp"]]
    return struct.pack(f"<{len(ids) + 1}H", *ids, 0xFFFF)


def encode_record(text):
    what, *rest = text.split()
    r = [int(what[1:]) - 0x8000 if what.startswith("w") else int(what), *map(int, rest)]
    return struct.pack(f"<{len(r)}h", *r)


def load(name):
    return json.loads((SCRIPT / f"{name}.json").read_text(encoding="utf-8"))


def story_names():
    return sorted(p.stem for p in SCRIPT.glob("0*_*.json"))


def encode_exe():
    """[(address, bytes)] of everything script/ says about the EXE's text range."""
    out = []
    for name in story_names():
        for e in load(name):
            out.append((int(e["id"], 16), bytes.fromhex(e["records"].replace(" ", "")) + b"\xff"))
            out += [(int(a, 16), bytes.fromhex(h)) for a, h in e["scripts"].items()]
    table = bytearray(4 * spawn.WORDS)
    for e in load("10_menu"):
        a = int(e["address"], 16)
        if e["id"].startswith("w"):
            out.append((a, encode_word(e)))
            struct.pack_into("<I", table, 4 * int(e["id"][1:]), a)
        elif e["id"] == "card_title":
            out.append((a, e["jp"].ljust(textmap.CARD_CHARS, "　").encode("cp932")))
    out.append((spawn.WORD_TABLE, bytes(table)))
    for e in load("lists"):
        slot = int(e["id"], 16) == textmap.SLOT_ROW
        body = b"".join(map(encode_record, e["records"]))
        out.append((int(e["id"], 16), body if slot else body + b"\xff\xff"))
    return out


def encode_knj():
    """.KNJ disc path -> bytes, from the page entries and the unused lines."""
    info = load("knj")
    path = {v["file"]: p for p, v in info.items() if v["file"] is not None}
    lines = collections.defaultdict(dict)

    def put(p, k, text, who):
        if lines[p].setdefault(k, text) != text:
            raise ValueError(f"{who}: {p} line {k} is {text!r} here and {lines[p][k]!r} elsewhere")

    for name in story_names():
        for e in load(name):
            rows, recs, under = e["jp"].split("\n"), records(e), iter(e.get("under", ""))
            for f, _, col, row in recs:
                if f in STAMPS:
                    if rows[row][col] != STAMPS[f]:
                        raise ValueError(f"{e['id']}: no {STAMPS[f]} at column {col} of line {row}")
                    rows[row] = (rows[row][:col] + next(under) + rows[row][col + 1:]).rstrip("　")
            for f, line, n, dest in recs:
                for k in range(n if f < pages.KNJS else 0):
                    put(path[f], line + k, rows[dest + k], e["id"])
    for p, v in info.items():
        for k, t in v["unused"].items():
            put(p, int(k), t, "knj.json")
    return {p: b"".join(encode_line(lines[p].get(k, "")) for k in range(-(-v["cells"] // krom.COLS)))[:v["cells"] * krom.CELL]
            for p, v in info.items()}


# ---- commands ----

def problems():
    """What keeps script/ from giving the original text back."""
    recon_check.unpack()
    missing = [n for n in build() if not (SCRIPT / f"{n}.json").is_file()]
    if missing:
        yield f"script/ lacks {', '.join(missing)}: run tools/extract.py"
        return
    exe, covered = pages.exe(), set()
    for a, b in encode_exe():
        covered.update(range(a, a + len(b)))
        if exe[a - pages.BASE:a - pages.BASE + len(b)] != b:
            yield f"{a:08X}: script/ encodes {b[:12].hex(' ')}.., the disc has " \
                  f"{exe[a - pages.BASE:a - pages.BASE + 12].hex(' ')}.."
    kinds = collections.defaultdict(list)
    lists = {x for a, r in spawn.lists() if not spawn.text(r) for x in range(a, a + 12 * len(r) + 2)}  # pictures only
    for a, kind in textmap.regions().items():
        if kind in ("page", "typing script", "word string", "word table", "sprite list", "memory card title") \
                and a not in covered and a not in lists:
            kinds[kind].append(a)
    for kind, xs in kinds.items():
        yield f"{len(xs)} bytes of {kind} are not in script/, from {xs[0]:08X}"
    knj, disc = encode_knj(), {p.relative_to(pages.TREE).as_posix(): p.read_bytes() for p in knj_files()}
    for p in sorted(set(knj) | set(disc)):
        if knj.get(p) != disc.get(p):
            yield f"{p}: script/ does not give the disc file back"
    for p, v in load("knj").items():
        o = int(v["exe"], 16) - pages.BASE if v["exe"] else None
        if o and exe[o:o + len(knj[p])] != knj[p]:
            yield f"{p}: script/ does not give the EXE copy at {v['exe']} back"
    if {v["file"] for v in load("knj").values() if v["exe"]} != set(pages.EMBEDDED):
        yield "knj.json names other EXE copies than pages.EMBEDDED"
    ids = collections.Counter(e["id"] for n in [*story_names(), "10_menu"] for e in load(n))
    yield from (f"{i} is in script/ {n} times" for i, n in ids.items() if n > 1)
    lost = {f"{a:08X}" for a, _ in pages.pages()} - set(ids)
    if lost:
        yield f"pages not in script/: {' '.join(sorted(lost))}"
    yield from textmap.problems()


def write(force):
    recon_check.unpack()
    SCRIPT.mkdir(exist_ok=True)
    for name, data in build().items():
        path = SCRIPT / f"{name}.json"
        if path.exists() and not force:
            print(f"kept    {path.name}")
            continue
        if path.exists() and isinstance(data, list):
            old = {e["id"]: e for e in load(name)}
            gone = [i for i in old if old[i].get("en") and i not in {e["id"] for e in data}]
            if gone:
                sys.exit(f"extract.py: {path.name} has English for {', '.join(gone)}, which the disc no longer gives")
            for e in data:
                e.update({k: old[e["id"]][k] for k in KEPT if old.get(e["id"], {}).get(k)})
        text = json.dumps(data, ensure_ascii=False, indent=1)
        text = re.sub(r"\[\n([\d\s,]+)\n\s*\]", lambda m: "[" + " ".join(m[1].split()) + "]", text)  # numbers on one line
        path.write_text(text + "\n", encoding="utf-8", newline="\n")
        print(f"written {path.name} ({len(data)} entries)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not a.check:
        write(a.force)
        return 0
    bad = list(problems())
    for b in bad:
        print("FAIL", b)
    if not bad:
        n = [e for name in [*story_names(), "10_menu"] for e in load(name)]
        print(f"extract check ok: {len(n)} entries, {len(load('knj'))} .KNJ files, "
              f"{sum(len(b) for _, b in encode_exe())} bytes of the EXE's text range encode back to the original")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
