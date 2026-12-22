"""Memory card editor: put any progress in the three save slots of a card the game itself wrote.

usage: python -X utf8 tools/debug/save.py OUT.mcd LEAD,STAGE[,LEVEL[,CLEARED]] ..   up to 3 slots, "-" = empty
         LEAD haruto|mutsuki|kazumi; STAGE 0-32, 3 for each opponent, 33 = story cleared (shown as 01); LEVEL 0-2 easy,
         normal, hard; CLEARED = sum of 1 easy, 2 normal, 4 hard: the small CLEAR labels
       python -X utf8 tools/debug/save.py --show CARD.mcd
       python -X utf8 tools/debug/save.py --cases DIR    the cards of CASES, for scene_states.py --sav-cases
       --base CARD.mcd   default: the card of the save_done warp (tools/debug/check_debug.py makes it)
Layout: file BISLPS-00668 in block 1 (0x2000). Three equal copies at +0x200, +0x280 and +0x300 of 128 bytes: three slots
of 6 bytes {lead (FF = empty), stage, cleared, 1, level, 2} (the 1 and 2 are what the game wrote), zeros, and the XOR of the first 127 bytes.
"""
import argparse
import functools
import operator
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "work/states/scenes/_run/save_done/memcard1.mcd"
LEADS = ["haruto", "mutsuki", "kazumi"]
COPIES, SIZE, SLOTS = (0x2200, 0x2280, 0x2300), 128, 3
EMPTY = bytes([0xFF, 0, 0, 0, 0, 0])
# name -> slots; slot 1 is the one the test route loads: each lead, each level, early and late in the story. The page its
# talk must show is entry (stage / 3) * 3 + lead of the table at 0x80078AB8.
CASES = {"haruto_kagamiko": ["haruto,3,0", "-", "-"],
         "mutsuki_yamiko": ["mutsuki,27,2,3", "kazumi,33,2,7", "haruto,33,1,2"],
         "kazumi_chairman": ["kazumi,30,1,7", "mutsuki,33,0,1", "-"]}
TALKS = 0x80078AB8


def talk_pair(name):
    lead, stage = CASES[name][0].split(",")[:2]
    return TALKS + (int(stage) // 3 * 3 + LEADS.index(lead)) * 8


def xor(b):
    return functools.reduce(operator.xor, b, 0)


def record(spec):
    if spec == "-":
        return EMPTY
    lead, *n = spec.split(",")
    stage, level, cleared = (list(map(int, n)) + [0, 0, 0])[:3]
    if lead not in LEADS or not 0 <= stage <= 33 or not 0 <= level <= 2 or not 0 <= cleared <= 7:
        sys.exit(f"save.py: bad slot {spec}")
    return bytes([LEADS.index(lead), stage, cleared, 1, level, 2])


def check(card):
    """The card's save data; exits when it isn't one the game wrote."""
    if card[:2] != b"MC" or card[0x8A:0x96] != b"BISLPS-00668" or card[0x2000:0x2002] != b"SC":
        sys.exit("save.py: no Haunted Junction save in block 1 of this card")
    copies = [bytes(card[o:o + SIZE]) for o in COPIES]
    if any(xor(c) for c in copies) or len(set(copies)) != 1:
        sys.exit("save.py: the three copies differ or have a wrong check byte")
    return copies[0]


def make(base, specs):
    card = bytearray(base)
    data = bytearray(check(card))
    slots = b"".join(record(s) for s in (specs + ["-"] * SLOTS)[:SLOTS])
    data[:len(slots)] = slots
    data[-1] = xor(data[:-1])
    for o in COPIES:
        card[o:o + SIZE] = data
    check(card)
    return bytes(card)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?")
    ap.add_argument("slots", nargs="*")
    ap.add_argument("--base", default=str(BASE))
    ap.add_argument("--show")
    ap.add_argument("--cases")
    a = ap.parse_args()
    if a.show:
        d = check(Path(a.show).read_bytes())
        for i in range(SLOTS):
            r = d[i * 6:i * 6 + 6]
            print(i + 1, "empty" if r[0] == 0xFF else f"{LEADS[r[0]]} stage {r[1]} level {r[4]} cleared {r[2]}", r.hex(" "))
        return
    base = Path(a.base).read_bytes()
    if a.cases:
        out = Path(a.cases)
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.mcd"):  # cards of cases since renamed
            old.unlink()
        for name, slots in CASES.items():
            (out / f"{name}.mcd").write_bytes(make(base, slots))
        print(f"{len(CASES)} cards in {out}")
    elif a.out and 1 <= len(a.slots) <= SLOTS:
        Path(a.out).write_bytes(make(base, a.slots))
    else:
        ap.error("give OUT.mcd and 1 to 3 slots, --show or --cases")


if __name__ == "__main__":
    main()
