"""English dialogue -> .KNJ pictures, page records and typing scripts (docs/script-format.md, docs/re/text.md).

Every page gets lines of its own in one file, so its record becomes {file, first line, lines, row 0}, in place. The file
is the one the original page read first; a page read from the copies inside the EXE stays there, because the disc may
be busy with a voice at that moment. Typing scripts keep their voices, waits and calls; only the line lengths change.
Text that needs more lines than a box has goes on in a further box, and a script that grows moves to the free area.
"""
import collections
import json
import re
from pathlib import Path

import numpy as np

import font
import krom
import pages
import textmap

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
LINE = krom.COLS * krom.CELL       # bytes of a line in a .KNJ file
MAX_LINES = 0x8000 // LINE         # the load buffer
PAGE_ROWS = 16
BOX_ROWS = 3
RECORDS = range(0x800646FC, 0x80064A48, 12)  # {u16 category 1, u16 file, address, size}: the copies inside the EXE


def load(name):
    return json.loads((SCRIPT / f"{name}.json").read_text(encoding="utf-8"))


def dumps(data):
    """The text of a script/*.json file, for every tool that writes one."""
    text = json.dumps(data, ensure_ascii=False, indent=1)
    text = re.sub(r"\[\n([\d\s,]+)\n\s*\]", lambda m: "[" + " ".join(m[1].split()) + "]", text)  # numbers on one line
    return text + "\n"


def names():
    return sorted(p.stem for p in SCRIPT.glob("0*_*.json"))


def cells(text):
    return max(1, -(-(font.LEFT + font.width(text) + 1) // 16))


def pack(text):
    """A line as 16 cells of 16 x 15 one-bit pixels."""
    b = font.bits(text, 16 * krom.COLS)
    return np.packbits(b.reshape(15, krom.COLS, 16).transpose(1, 0, 2), axis=2).tobytes()


class Page:
    """One entry laid out: rows (every line on the page) and, for typed pages, boxes = [[line, ..] ..]."""

    def __init__(self, entry, text):
        self.id, self.typed, w = entry["id"], "boxes" in entry, entry["max"]
        if not self.typed:
            self.rows = [ln for t in text.split("\n") for ln in font.wrap(t, w)]
            if len(self.rows) > entry["lines"]:
                raise ValueError(f"{self.id}: {len(self.rows)} lines, {entry['lines']} show")
        else:
            # boxes are separated by an empty line; "|" in a box: the rest is only typed by scripts that type the
            # whole original page (Hanako's call)
            self.boxes, self.original = [], entry["boxes"]
            for box in text.split("\n\n"):
                first, _, rest = box.partition("|")
                lines = font.wrap(first, w)
                self.boxes.append((lines + (font.wrap(rest, w) if rest else []), len(lines)))
            self.rows = [ln for lines, _ in self.boxes for ln in lines]
            if len(self.boxes) < len(entry["boxes"]):
                raise ValueError(f"{self.id}: {len(self.boxes)} boxes, the original has {len(entry['boxes'])}")
        if len(self.rows) > PAGE_ROWS:
            raise ValueError(f"{self.id}: {len(self.rows)} lines, a page holds {PAGE_ROWS}")


# ---- typing scripts ----

def tokens(script):
    i, out = 0, []
    while i < len(script):
        n = 1 + textmap.SCRIPT_ARGS.get(script[i], 0)
        out.append(script[i:i + n])
        i += n
    return out


def split(script):
    """[(tokens before the text, lines typed, tokens after it)] for each box; the text's own tokens are dropped."""
    out, pre, n, post = [], b"", 0, b""
    for t in tokens(script):
        c = t[0]
        if c <= 0x10 or c == 0xFE:
            if post:
                raise ValueError("text after the wait of a box")
            n += c == 0xFE
        elif c in (0xF9, 0xFA, 0xFB):
            if n:
                out.append((pre, n, post))
                pre, n, post = b"", 0, b""
            pre += t
        else:
            post += t
            if c in (0xFC, 0xF7, 0xFF):
                out.append((pre, n, post))
                pre, n, post = b"", 0, b""
    return out


def typing(lines):
    return b"".join(bytes([cells(ln), 0xFE]) for ln in lines)


def rewrite(addr, script, first, by_id):
    """The script at addr, on page `first`, with the English lines of its pages."""
    page, k, out = by_id[first], 0, b""
    parts = split(script)
    for i, (pre, n, post) in enumerate(parts):
        chain = [t for t in tokens(pre) if t[0] == 0xFB]
        if chain:
            page, k = by_id[f"{textmap.u32(textmap.CHAIN + 4 * chain[0][1]):08X}"], 0
        if not n:
            out += pre + post
            continue
        if k >= len(page.boxes):
            raise ValueError(f"script {addr:08X}: page {page.id} has no box {k + 1}")
        more = b"\xf8\xf7" if b"\xf8" in script else b"\xfd\xfc"
        lines, short = page.boxes[k]
        chunks = [lines[:short] if n < page.original[k] else lines]
        last = i + 1 == len(parts) or any(t[0] == 0xFB for t in tokens(parts[i + 1][0])) or not parts[i + 1][1]
        k += 1
        if last:  # boxes the original does not have
            chunks += [b for b, _ in page.boxes[k:]]
            k = len(page.boxes)
        chunks = [c[j:j + BOX_ROWS] for c in chunks for j in range(0, len(c), BOX_ROWS)]
        out += pre + more.join(map(typing, chunks)) + post
    return out


# ---- the build step ----

def text_of(entry):
    """What the build draws: the English, or the original's place in the script while there is none."""
    if entry["en"]:
        return entry["en"]
    boxes = len(entry.get("boxes", []))
    return "\n\n".join([f"[{entry['id']}]"] + ["..."] * (boxes - 1)) if boxes else f"[{entry['id']}]"


def insert(tree, exe, texts=None):
    """Write the English pages into the tree's .KNJ files and the EXE (tools/exe.py). Call after exe.text_code()."""
    entries = [(n, e) for n in names() for e in load(n)]
    texts = texts or {e["id"]: text_of(e) for _, e in entries}
    by_id = {e["id"]: Page(e, texts[e["id"]]) for _, e in entries}

    # which file holds which page
    lines = collections.defaultdict(list)
    place = {}
    for _, e in entries:
        used = [bytes.fromhex(r)[0] for r in e["records"].split()]
        used = [f for f in used if f < pages.KNJS]
        on_disc = [f for f in used if f not in pages.EMBEDDED]
        rows = by_id[e["id"]].rows
        pool = on_disc or [f for f in used if f in pages.EMBEDDED]
        for f in pool + sorted(set(lines) if on_disc else pages.EMBEDDED):
            if len(lines[f]) + len(rows) <= MAX_LINES and (f in pages.EMBEDDED) == (not on_disc):
                break
        else:
            raise ValueError(f"{e['id']}: no .KNJ file has room")
        place[e["id"]] = f, len(lines[f])
        lines[f] += rows

    for p, counts in textmap.LINE_COUNTS.items():
        rows = by_id[f"{p:08X}"].rows
        for k, a in enumerate(counts):
            exe.write(a, bytes([cells(rows[k]) if k < len(rows) else 1]), f"cells typed in line {k} of {p:08X}")

    for f, rows in lines.items():
        data = b"".join(map(pack, rows))
        if f in pages.EMBEDDED:
            rec = next(r for r in RECORDS if exe.u32(r) == f << 16 | 1)
            a = exe.add(data, f"{pages.EMBEDDED[f]}.KNJ")
            exe.write(rec + 4, a.to_bytes(4, "little") + len(data).to_bytes(4, "little"), f"record of file {f:02X}")
        else:
            (Path(tree) / pages.files()[f][1].relative_to(pages.TREE)).write_bytes(data)

    for a, x in textmap.CREDITS_X.items():
        exe.write(a + 2, x.to_bytes(2, "little"), "x of a credits page beside a portrait")

    for _, e in entries:
        a, page = int(e["id"], 16), by_id[e["id"]]
        room = 4 * len(e["records"].split())
        f, first = place[e["id"]]
        recs = records(page, f, first, room)
        exe.write(a, recs + b"\xff", f"page {e['id']}")
        for s, old in e["scripts"].items():
            old, at = bytes.fromhex(old), int(s, 16)
            new = rewrite(at, old, e["id"], by_id)
            if len(new) <= len(old):
                exe.write(at, new, f"script {s}")
            else:
                exe.repoint(at, exe.add(new, f"script {s}", 1), f"script {s}")
    return by_id


def records(page, f, first, room):
    """The page's records: its lines, then the rows below cleared where the whole page shows and a record is free."""
    n = len(page.rows)
    out = bytes([f, first, n, 0])
    if not page.typed and n < PAGE_ROWS and room >= 8:
        out += bytes([0xFE, 0, PAGE_ROWS - n, n])
    return out
