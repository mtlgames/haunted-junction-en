"""Width gate: every text group has a box measured in the game, and every English text fits its own.

usage: python -X utf8 tools/boxes_check.py            (part of tools/check.py)
       python -X utf8 tools/boxes_check.py --shots    copy the proof shots of docs/boxes.tsv from a marker run:
                                                      build.py --marker, then check_debug.py and viewer.py for that disc
1. Every group of texts has a row in docs/boxes.tsv, and every row has texts.
2. No entry allows more pixels than its group's box was measured to show ("max" of script/*.json, docs/boxes.tsv).
3. The build's own layout of every entry: too long, too many lines or boxes = an error, before any disc is built.
4. The skill's boxes.py: a proof shot for each group. The shots are not in the repo: a clone without
   work/qa/shots/boxes/ says that it did not look at them (marker_check.py makes them again).
Without the dump, the BIOS or the disc tools nothing is checked.
"""
import argparse
import csv
import re
import shutil
import subprocess
import sys
from pathlib import Path

import disc
import menus
import story
from disc import ROOT

BOXES = ROOT / "docs/boxes.tsv"
SHOTS = ROOT / "work/qa/shots/boxes"
TEXT = ROOT / "work/tmp/text.tsv"
MARKER = ROOT / "work/states/marker"


def group(name, entry):
    if name == "08_credits":  # the picture's x differs from page to page
        return f"credits {entry['max']}"
    if name:
        return name[3:]
    where = re.sub(r"\W*\b[0-9A-F]{2}(:[0-9A-F]+)?( and 30)?$", "", entry["where"])
    return re.sub(r": (easy|normal|hard)$|; .*$", "", where)


def entries():
    """[(group, entry, text as drawn)] of every text the build draws."""
    out = [(group(n, e), e, story.text_of(e)) for n in story.names() for e in story.load(n)]
    return out + [(group("", e), e, menus.text_of(e)) for e in menus.load()]


def boxes():
    with BOXES.open(encoding="utf-8", newline="") as f:
        return {r[0]: r for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r and not r[0].startswith("#")}


def fits(table):
    """Errors of 2 and 3."""
    bad = []
    for g, e, text in entries():
        if g in table and e["max"] > int(table[g][2]):
            bad.append(f"{e['id']}: allows {e['max']} px, box {g!r} shows {table[g][2]}")
        try:
            if "place" not in e:
                story.Page(e, text)
            elif e["place"] == "letters":
                menus.letter_ids(e, text)
            else:
                menus.check(e, text)
        except (ValueError, KeyError) as err:
            bad.append(f"{e['id']}: {err}")
    return bad


def copy_shots(table):
    for g, _, _, shot, _ in table.values():
        src = MARKER / Path(shot).name
        if Path(shot).name.startswith("page_"):
            src = ROOT / "work/qa/viewer_marker" / Path(shot).name
        (ROOT / shot).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, ROOT / shot)
    print(f"{len(table)} shots copied")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shots", action="store_true")
    a = ap.parse_args()
    if disc.missing():
        print(f"boxes skipped, missing: {', '.join(disc.missing())}")
        return 0
    disc.pristine()
    table = boxes()
    if a.shots:
        copy_shots(table)
    all_ = entries()
    bad = fits(table)
    unused = set(table) - {g for g, _, _ in all_}
    bad += [f"docs/boxes.tsv: no text is in group {g!r}" for g in sorted(unused)]
    bad += [f"docs/boxes.tsv: no row for group {g!r}" for g in sorted({g for g, _, _ in all_} - set(table))]
    if SHOTS.is_dir():
        from skill import SKILL  # only here: a clone's check runs without the skill
        TEXT.parent.mkdir(parents=True, exist_ok=True)
        line = lambda s: s.replace("\t", " ").replace("\n", "\\n")  # noqa: E731
        TEXT.write_text("".join(f"{e['id']}\t{g}\t{line(e['jp'])}\t{line(t)}\n" for g, e, t in all_), encoding="utf-8",
                        newline="\n")
        r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/boxes.py"), str(TEXT), str(BOXES),
                            "--root", str(ROOT)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        print((r.stdout + r.stderr).strip())
        if r.returncode:
            bad.append("boxes.py failed")
    else:
        print(f"no {SHOTS.relative_to(ROOT).as_posix()}/: the proof shots of docs/boxes.tsv were not checked")
    for b in bad:
        print("BAD", b)
    print(f"boxes: {len(all_)} texts in {len(table)} groups, {len(bad)} errors")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
