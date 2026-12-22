"""Glyph torture test: every printable ASCII character and double spaces, in the dialogue box and in both menu styles.

usage: python -X utf8 tools/torture.py        builds build/qa.bin, warps to one scene for each style, compares the shots
                                              with the pictures the build drew (tools/debug/drawn.py); exit 1 on a miss
Shots: work/states/qa/. "|" is syntax in dialogue (docs/script-format.md), so only the menus show it.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import font

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools/debug"))
import drawn  # noqa: E402

ASCII = "".join(map(chr, range(33, 127)))
TALK = "8007849C"                       # four boxes in talk_haruto_nino: the shot shows the first
HOWTO = [f"8007659C:{k}" for k in (1, 4, 8, 12, 16, 20, 24)]  # plain menu lines on one screen
BOLD = ["80079980:1", "80079980:3", "80079980:5", "80079980:7",  # the main menu
        "800799E4:1", "800799E4:3", "80079A24:1", "80079A24:3"]  # the two menus after 2P Mode
SCREEN = {"8007659C": "howto_menu", "80079980": "menu_main", "800799E4": "menu_versus", "80079A24": "menu_versus_mode"}
SCENES = "talk_haruto_nino|" + "|".join(SCREEN.values())


def cut(text, widths, bold=False):
    """The text in pieces that fit widths, in order."""
    out = []
    for w in widths:
        n = len(text)
        while font.width(text[:n], bold) > w:
            n -= 1
        out.append(text[:n])
        text = text[n:]
    return out, text


def texts():
    menus = {e["id"]: e for e in json.loads((ROOT / "script/11_screens.json").read_text(encoding="utf-8"))}
    plain = ASCII.replace("|", "")
    talk, rest = cut(plain[:62], [220, 220])
    if rest:
        raise ValueError(f"no room for {rest!r}")
    out = {TALK: "\n".join([*talk, plain[62:80] + "  a  b"]) + "\n\n" + plain[80:] + "  two  spaces\n\n.\n\n."}
    parts, rest = cut(ASCII, [menus[i]["max"] - 1 for i in HOWTO])
    if rest:
        raise ValueError(f"no room for {rest!r}")
    out |= {i: t or "a  b   c" for i, t in zip(HOWTO, parts)}
    parts, rest = cut(ASCII, [menus[i]["max"] - 1 for i in BOLD], True)
    if rest:
        raise ValueError(f"no room for {rest!r}")
    out |= {i: t or "a  b" for i, t in zip(BOLD, parts)}
    return out


def main():
    want = texts()
    qa = [x for i, t in want.items() for x in ("--qa", f"{i}={t}")]
    for cmd in (["tools/build.py", *qa],
                ["tools/debug/check_debug.py", "--rom", "build/qa.cue", "--only", f"^({SCENES})$"]):
        r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        if r.returncode:
            print(r.stdout[-2000:] + r.stderr[-2000:])
            return 1
    data = json.loads((ROOT / "build/qa.json").read_text(encoding="utf-8"))
    shot = {n: np.asarray(Image.open(ROOT / f"work/states/qa/{n}.png").convert("RGB")) for n in SCENES.split("|")}
    bad = [t for t in data["pages"][TALK][:3] if not drawn.has_line(drawn.text_parts(shot["talk_haruto_nino"]), t)]
    for i, t in want.items():
        if ":" in i:
            if not drawn.has_phrase(shot[SCREEN[i[:8]]], *data["menus"][i]):
                bad.append(t)
    print(f"torture: {len(want)} texts, {len(bad)} not drawn right")
    for t in bad:
        print("BAD", t)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
