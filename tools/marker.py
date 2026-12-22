"""Marker texts: every entry of script/ filled to the limit of its box, each line starting with its id.

`build.py --marker` puts them on the disc: a box that shows no id holds text we don't have, a cut line a wrong limit.
Each line ends in "|" right at the limit, so a missing "|" in a shot shows the cut.
"""
import font
import menus
import story

FILLER = "The quick brown fox jumps over the lazy dog and packs my box with five dozen liquor jugs"


def fill(tag, w, bold=False, end="|"):
    """tag + filler + end, exactly w pixels wide or up to three less."""
    if font.width(tag, bold) > w:
        return tag[-max(1, next(n for n in range(len(tag), 0, -1) if font.width(tag[-n:], bold) <= w)):]
    text = tag
    for c in " " + FILLER:
        if font.width(text + c + end, bold) > w:
            break
        text += c
    for c in "WmnirI. ":        # close the last gap
        while font.width(text + c + end, bold) <= w and c != " ":
            text += c
    return text + end if font.width(text + end, bold) <= w else text


def page(entry):
    w = entry["max"]
    tag = entry["id"][2:]
    if "boxes" in entry:
        n = len(entry["boxes"])
        # full boxes of three lines, as long as the page holds them and it is not one of the 20 files in the EXE
        size = [3] * n if 3 * n <= story.PAGE_ROWS else entry["boxes"]
        k, out = 0, []
        for b in size:
            out.append("\n".join(solid(fill(f"{tag}.{k + j}", w)) for j in range(b)))
            k += b
        if entry["id"] == "80078D2C":
            out[0] = out[0].replace("\n", "|\n", 1) if "|\n" not in out[0] else out[0]
        return "\n\n".join(out)
    return "\n".join(solid(fill(f"{tag}.{k}", w)) for k in range(entry["lines"]))


def solid(text):
    """The box separator "|" is syntax in a story text; draw a "!" there instead."""
    return text.replace("|", "!")


def story_texts():
    return {e["id"]: page(e) for n in story.names() for e in story.load(n)}


def menu_texts():
    """The id, a gap, and "|" at the limit: full lines of filler would not fit the letter sheets."""
    out = {}
    for e in menus.load():
        text = e["id"][4:] if ":" in e["id"] else e["id"]
        while font.width(text + " |", e["bold"]) <= e["max"]:
            text += " "
        out[e["id"]] = ("TEST" if e["place"] == "letters" else menus.latin(e["jp"]) if e["place"] == "original"
                        else text + "|")
    return out
