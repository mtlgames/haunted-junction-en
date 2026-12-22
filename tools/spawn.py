"""Sprite spawn lists in the EXE: the game's menu/system text is one sprite per letter.

A list (read by F_80032710) is 12-byte records of s16 {id | flags, x, y, slot, depth, attr}, ended by id -1:
  id & 0x3FFF  index into the animation table at 800737DC; bit 15 picks F_80032954 (else F_800328D0/F_80032840)
  slot -1      take a free slot, else a fixed slot; id -2 skips the record
Letters are animations 0xF8 + cell of TEX2/KANA.TEX (tbl/kana_cells.txt), plus the menu font and the pad labels.

usage: python -X utf8 tools/spawn.py            every list with letters, as text
       python -X utf8 tools/spawn.py ADDR       one list, record by record
       python -X utf8 tools/spawn.py --all      lists without letters too
"""
import argparse
import functools
import struct
from pathlib import Path

import pages

ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT / "work/disc/tree/SLPS_006.68"
BASE = 0x8000F800
ANIM = 0x800737DC
ANIMS = 917
TEX_KANA, TEX_MENU, TEX_PAD = 68, 13, 53
DATA_LO, DATA_HI = 0x80062000, 0x80088000
WORD_TABLE, WORDS = 0x80076D78, 130  # (114 is null)pointers to u16 animation-id strings, FFFF-terminated

MENU_CELLS = {0: "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰ", 1: "ＱＲＳＴＵＶＷＸＹＺと回１２３４", 2: "５６７８９０☆☆☆☆☆☆☆☆",
              3: "あイエオコレシジスタッテトドなバ", 4: "ピプモャュョヨリりレンー"}  # two レ drawings
PAD_CELLS = {0: "移動選択公転円拡大縮小右回り左", 1: "自転ー（）下上"}


@functools.cache
def exe():
    return EXE.read_bytes()


def u16(a):
    return struct.unpack_from("<H", exe(), a - BASE)[0]


def u32(a):
    return struct.unpack_from("<I", exe(), a - BASE)[0]


@functools.cache
def anims():
    """id -> (texture index, u, v, w, h) of the animation's first frame."""
    out = {}
    for i in range(ANIMS):
        d = u32(ANIM + i * 8)
        frames = u32(d + 8)
        if not 0x80010000 <= frames < 0x80137000:
            continue
        q = u32(frames + 4)
        if not 0x80010000 <= q < 0x80137000:
            continue
        r = exe()[q - BASE:q - BASE + 7]
        out[i] = (u16(ANIM + i * 8 + 4), r[0], r[1], r[5], r[6])
    return out


@functools.cache
def letters():
    """animation id -> character, for the three letter sheets."""
    kana = (ROOT / "tbl/kana_cells.txt").read_text(encoding="utf-8").split("\n")
    out = {}
    for i, (tex, u, v, w, h) in anims().items():
        if not (w in (15, 16) and h in (15, 16)):
            continue
        if tex == TEX_KANA:
            out[i] = kana[v // 16][u // 16]
        elif tex == TEX_MENU:
            if v // 16 == 5 and 3 <= u // 16 <= 10:
                out[i] = "練習用個はじめて"[u // 16 - 3]
            elif u // 16 < len(MENU_CELLS.get(v // 16, "")):
                out[i] = MENU_CELLS[v // 16][u // 16]
        elif tex == TEX_PAD and v >= 128:
            row = PAD_CELLS.get((v - 128) // 16, "")
            if u // 16 < len(row):
                out[i] = row[u // 16]
    return out


@functools.cache
def words():
    """[(string address, [ids])] of the word table; id 0 is a space."""
    out = []
    for i in range(WORDS):
        p = q = u32(WORD_TABLE + i * 4)
        while p and u16(q) != 0xFFFF:
            q += 2
        out.append((p, [u16(a) for a in range(p, q, 2)]))
    return out


def is_word(rid):
    """Bit 15 of a record's id: it draws a whole string of the word table."""
    return bool(rid & 0x8000)


def word_text(ids):
    return "".join("　" if i == 0 else letters().get(i, f"[{i}]") for i in ids)


def records(a):
    """Records of the list at a, or None when it isn't one."""
    out = []
    while a + 2 <= DATA_HI:
        rid = struct.unpack_from("<h", exe(), a - BASE)[0]
        if rid == -1:
            return out
        r = struct.unpack_from("<6h", exe(), a - BASE)
        known = (r[0] & 0x3FFF) < WORDS if is_word(r[0]) else (r[0] & 0x3FFF) in anims()
        if rid != -2 and (not known or not -400 <= r[1] <= 700 or not -400 <= r[2] <= 700
                          or not -1 <= r[3] <= 0x200):
            return None
        out.append((a, *r))
        a += 12
        if len(out) > 400:
            return None
    return None


def lists():
    """(address, records) of every list something in the EXE points at (a blind scan finds chance matches).

    Three ways in: a reference to the list; one to its first record's x or y (the cursor that the code moves), so also
    look 2 and 4 bytes earlier; and a list with words straight after another one, reached through a base register."""
    strings = range(min(a for a, _ in words() if a), WORD_TABLE + 4 * WORDS)  # letter ids there are words, not records
    found, todo = {}, [a for r in pages.refs() if not r & 1 and r not in strings for a in (r, r - 2, r - 4)]
    while todo:
        a = todo.pop()
        r = records(a) if a not in found and DATA_LO <= a else None
        if r and plausible(r):
            found[a] = r
            end = r[-1][0] + 12 + 2
            follow = end + 3 & ~3
            if any(is_word(x[1]) and x[1] != -2 for x in records(follow) or []):
                todo.append(follow)
    inner = {x[0] for r in found.values() for x in r[1:]}  # a reference into the middle of a longer list
    for a in sorted(set(found) - inner):
        yield a, found[a]


def plausible(recs):
    """A match that starts on another field reads the next record's id and x as depth and attr, or an id as x.
    Such a match must not hide the real list: drop a letter at y 0-1 and a depth no list uses."""
    return not any(rid != -2 and (not -1 <= depth <= 255 or
                                  not is_word(rid) and rid & 0x3FFF in letters() and y in (0, 1))
                   for _, rid, _, y, _, depth, _ in recs)


def text(recs):
    """Letters grouped into lines by y, then runs by x (gaps over 24 px split a run)."""
    rows = {}
    for _, rid, x, y, slot, *_ in recs:
        if rid == -2:
            continue
        ch = f"W{rid & 0x3FFF}:{word_text(words()[rid & 0x3FFF][1])}" if is_word(rid) else letters().get(rid)
        if ch:
            rows.setdefault(y, []).append((x, ch))
    out = []
    for y in sorted(rows):
        run, last = "", None
        for x, ch in sorted(rows[y]):
            if last is not None and x - last > 24:
                run += " / "
            run += ch
            last = x
        out.append((y, sorted(rows[y])[0][0], run))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("addr", nargs="?", type=lambda s: int(s, 16))
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    if a.addr:
        for r in records(a.addr) or []:
            i = r[1] & 0x3FFF
            what = f"word {word_text(words()[i][1])}" if is_word(r[1]) else f"{anims().get(i)} {letters().get(i, '')}"
            print(f"{r[0]:08x} id {i:3d} flags {r[1] >> 14 & 3} x {r[2]:4d} y {r[3]:4d} slot {r[4]:3d} depth {r[5]:3d} "
                  f"attr {r[6] & 0xFFFF:04x}  {what}")
        return
    n = 0
    for addr, recs in lists():
        t = text(recs)
        if not t and not a.all:
            continue
        n += 1
        if not a.all and not any(is_word(r[1]) for r in recs if r[1] != -2):
            continue
        other = sum(1 for r in recs if r[1] != -2 and not is_word(r[1]) and r[1] not in letters())
        print(f"{addr:08x} {len(recs)} records, {other} not letters")
        for y, x, run in t:
            print(f"    y{y:4d} x{x:4d}  {run}")
    print(n, "lists")


if __name__ == "__main__":
    main()
