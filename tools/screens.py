"""Menu and system text as it reads on screen: one entry per line, joined from the words and letters that make it up.

tools/extract.py writes the entries to script/11_screens.json; tools/menus.py draws their English. The original builds
a sentence from several words of its table (メモリーカード + がありません。), so the word is no unit to translate.
"""
import re

import pages
import spawn

JAPANESE = re.compile("[\u3040-\u30ff\u4e00-\u9fff]")
GAP = 16                        # pixels between two records that still read as one line
CENTER, MARGIN = 160, 304       # middle of the screen; last pixel a line may reach
PATCHED = range(115, 121)       # words whose list records the game overwrites, by difficulty (scene 33)
NAMES_X = 0x80079D20            # s16 x of the names 21-32 on the versus character select
END_LIST = 0x80079460           # after the credits: a block of centred lines
STORY_SELECT = 0x80079ED0       # names in the middle of three portraits
LAST_SLOTS = {(0x80076F80, 6): 5}  # sprites a list's last line may use, from the other list in the same place
# Words that code draws, not a list: word -> (x, y, cells it may use, how it is placed, where)
BY_CODE = {20: (40, 16, 15, "center", "versus character select, heading"),
           110: (112, 96, 0, "center", "save: done"), 127: (80, 96, 0, "center", "save: failed"),
           **{w: (96, 176 + 16 * (w % 2 == 0), 0, "left", "the 2P-mode message after a cleared story: "
                  + ("easy", "normal", "hard")[(w - 115) // 2]) for w in PATCHED}}
TRIES = 103                     # "tries left" in a match: letters of the menu font, the only sheet loaded there
KANA = 68                       # texture of the letter sheet
UNUSED = 0x80079A64             # a menu "story mode / practice with 2 blocks" that nothing in the EXE points to


def cells(rid):
    return len(spawn.words()[rid & 0x3FFF][1]) if spawn.is_word(rid) else 1


def letter(rid):
    if spawn.is_word(rid):
        return spawn.word_text(spawn.words()[rid & 0x3FFF][1])
    c = spawn.letters().get(rid & 0x3FFF, "☆")
    return None if c == "☆" else c


def lines(recs):
    """Record indexes of a sprite list, grouped into the lines tools/menus.py has to draw: those with Japanese, and those
    with letters of KANA.TEX, which it replaces. recs: (address, id, x, y, slot, ..)."""
    out, run, start, end, y0 = [], [], 0, 0, None
    for i, (_, rid, x, y, *_) in enumerate(recs):
        if rid == -2:
            continue
        word = rid & 0x3FFF if spawn.is_word(rid) else None
        t = None if word in PATCHED or word == TRIES else letter(rid)
        if t is None:
            continue
        if run and y == y0 and start <= x <= end + GAP:  # the original draws について twice in demo B's line
            run.append(i)
        else:
            out.append(run)
            run, start, end = [i], x, 0
        y0, end = y, max(end, x + 16 * cells(rid))
    out.append(run)
    return [r for r in out if JAPANESE.search("".join(letter(recs[i][1]) for i in r))
            or any(spawn.anims()[k][0] == KANA for i in r for k in ids(recs[i][1]) if k)]


def ids(rid):
    return spawn.words()[rid & 0x3FFF][1] if spawn.is_word(rid) else [rid & 0x3FFF]


def entries(screen):
    """The content of script/11_screens.json; screen: list address -> name of the screen."""
    out = []

    def add(id_, where, jp, x, y, slots, bold, place, most):
        out.append({"id": id_, "where": where, "jp": jp, "en": "", "notes": "", "hint": "", "x": x, "y": y,
                    "cells": slots, "bold": bold, "place": place, "max": most})

    for a, recs in spawn.lists():
        if a == UNUSED or not spawn.text(recs):
            continue
        for run in lines(recs):
            first, last = recs[run[0]], recs[run[-1]]
            x, y, slot = first[2], first[3], first[4]
            jp, end = "", x
            for i in run:
                if recs[i][2] >= end:
                    jp += "　" * ((recs[i][2] - end) // 16) + letter(recs[i][1])
                end = max(end, recs[i][2] + 16 * cells(recs[i][1]))
            bold = any(spawn.anims()[k][0] == spawn.TEX_MENU for i in run for k in ids(recs[i][1]) if k)
            alone = sum(r[3] == y and r[1] != -2 for r in recs) == len(run)
            slots = 0
            if slot >= 0:  # sprites up to the next one in use
                later = [r[4] for r in recs if r[1] != -2 and r[4] > last[4]]
                slots = LAST_SLOTS.get((a, run[0])) or (min(later) if later else last[4] + cells(last[1])) - slot
            if a == STORY_SELECT and y > 100:
                x = min((64, 160, 256), key=lambda c: abs(c - (x + end) // 2))
                place, most = "name", 92
            elif not JAPANESE.search(jp):
                place, most = "original", end - x - 2  # English already: menus.py keeps its letters
            elif a == END_LIST or slot == -1 and alone and x >= 40 and abs(x + end - 2 * CENTER) <= 48:
                place, most = "center", 2 * (MARGIN - CENTER)
            else:
                place, most = "left", min(MARGIN - x, 16 * slots - 2 if slots else 999)
            add(f"{a:08X}:{run[0]}", screen(a), jp, x, y, slots, bold, place, most)
    for w, (x, y, slots, place, where) in sorted(BY_CODE.items()):
        add(f"w{w:03d}", where, spawn.word_text(spawn.words()[w][1]), x, y, slots, False, place,
            2 * (CENTER - x) - 2 if place == "center" else MARGIN - x)  # 2: the outline's pixel left of the text
    for w in range(21, 33):
        text = spawn.word_text(spawn.words()[w][1])
        x = pages.exe()[NAMES_X - pages.BASE + 2 * (w - 21)] + 8 * len(text)
        add(f"w{w:03d}", "versus character select, name on the portrait", text, x, 72 + 64 * ((w - 21) // 4), 0, False,
            "name", 56)  # the cursor's frame covers the rest of a portrait
    add(f"w{TRIES}", "under CONTINUE: how many are left; the number stands in front (\"2 LEFT\")",
        spawn.word_text(spawn.words()[TRIES][1]), 208, 128, 4, True, "letters", 64)
    return out
