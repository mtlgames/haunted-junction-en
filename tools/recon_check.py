"""Phase 1 check: the recon notes exist and what they claim still holds against the disc.

  python -X utf8 tools/recon_check.py

Exits 0 when:
- docs/re/{disc,text,graphics,sources}.md have the required sections and docs/re/README.md indexes them;
- every .KNJ cell decodes, and the 20 embedded copies equal their disc files at the addresses in disc.md;
- the page, spawn-list and word counts are the ones text.md states;
- every .TEX parses with an exact size, and every survey row names a texture that exists, with its size, and has a plan.
Reads work/disc/tree; unpacks the disc there first if it is missing.
"""
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TREE = ROOT / "work/disc/tree"
CUE = "rom/Haunted Junction - Seitokai Badge o Oe! (Japan).cue"
DOCS = {
    "disc.md": ["## File tables", "## Embedded copies", "## Free space", "## Voices"],
    "text.md": ["## Encoding A", "## Pointer format A", "## Encoding B", "## Pointer format B", "## Text ranges"],
    "graphics.md": ["## Format", "## Survey"],
    "sources.md": ["## Earlier patches", "## English names"],
}
ROWS = 15
KNJ_FILES, TEX_FILES, EMBEDDED_TEX = 93, 186, 51
CLEAR_WORDS = {67, 68, 69}  # EASY / NORMAL / HARD CLEAR pictures, not letters


def unpack():
    if (TREE / "SLPS_006.68").is_file():
        return
    exe = next((ROOT / "tools/mkpsxiso").rglob("dumpsxiso.exe"))
    TREE.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(exe), "-x", "work/disc/tree", "-s", "work/disc/layout.xml", CUE], cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL)


def doc(name):
    p = ROOT / "docs/re" / name
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def check_docs():
    index = doc("README.md")
    for name, heads in DOCS.items():
        if name not in index:
            yield f"docs/re/README.md does not index {name}"
        for h in heads:
            if not re.search("^" + re.escape(h), doc(name), re.M):
                yield f"docs/re/{name} lacks the section {h!r}"


def check_text():
    import krom
    import pages
    import spawn
    knj = sorted(TREE.glob("MSG*/*.KNJ"))
    if len(knj) != KNJ_FILES:
        yield f"{len(knj)} .KNJ files, expected {KNJ_FILES}"
    for p in knj:
        bad = [b for _, bs in krom.lines(p.read_bytes()) for b in bs]
        if bad:
            yield f"{p.name}: {len(bad)} cells do not decode"
    stated = dict(re.findall(r"([A-Z]{4}[0-9A-F]{2}) (80[0-9A-F]{6})", doc("disc.md")))
    if set(stated) != set(pages.EMBEDDED.values()):
        yield "disc.md and pages.EMBEDDED list different embedded files"
    for i, name in pages.EMBEDDED.items():
        want = pages.files()[i][1].read_bytes()
        o = int(stated.get(name, "80010000"), 16) - pages.BASE
        if pages.exe()[o:o + len(want)] != want:
            yield f"{name}: the EXE copy at {stated.get(name)} differs from the disc file"
    ps = list(pages.pages())
    lines = {(f, k) for f, (_, _, ls) in pages.files().items() for k, t in enumerate(ls) if t}
    shown = {(f, line + k) for _, p in ps for f, line, n, _ in p if f < pages.KNJS for k in range(n)} & lines
    lists = sum(1 for _, r in spawn.lists() if spawn.text(r))
    text = doc("text.md")
    for claim in (f"finds {len(ps)} pages", f"{len(shown):,} of the {len(lines):,} lines",
                  f"{len(lines) - len(shown)} lines are shown by no page", f"prints {lists} referenced lists"):
        if claim not in " ".join(text.split()):
            yield f"text.md does not say {claim!r}, which is what the disc gives"
    for i, (_, ids) in enumerate(spawn.words()):
        if i not in CLEAR_WORDS and any(x and x not in spawn.letters() for x in ids):
            yield f"word {i} has a letter that does not decode: {spawn.word_text(ids)}"


def check_graphics():
    import tex
    files = {str(p.relative_to(TREE)).replace("\\", "/"): p for p in TREE.rglob("*.TEX")}
    if len(files) != TEX_FILES:
        yield f"{len(files)} .TEX files, expected {TEX_FILES}"
    size = {}
    for name, p in files.items():
        w, h, bpp, px = tex.load(p)
        size[name] = (w, h, bpp)
        if p.stat().st_size != 16 + w * h * bpp // 8 or len(px) != w * h:
            yield f"{name}: size does not match its header"
    exe = (TREE / "SLPS_006.68").read_bytes()
    embedded = {a: (w, h) for a, w, h in embedded_headers(exe)}
    if len(embedded) != EMBEDDED_TEX:
        yield f"{len(embedded)} textures in the EXE, expected {EMBEDDED_TEX}"
    rows = [[c.strip() for c in ln.strip("|\n").split("|")] for ln in doc("graphics.md").splitlines()
            if re.match(r"\| \d+ \|", ln)]
    if len(rows) != ROWS:
        yield f"survey has {len(rows)} rows, expected {ROWS}"
    last = None
    for r in rows:
        if len(r) != 6 or not all(r):
            yield f"survey row {r[0]} has an empty or missing column"
            continue
        m = re.match(r"(\d+)x(\d+) (\d)bpp", r[2])
        want = tuple(map(int, m.groups())) if m else last
        last = want
        if r[1].startswith("0x"):
            if embedded.get(int(r[1].split()[0], 16)) != want[:2]:
                yield f"survey row {r[0]}: no {want[0]}x{want[1]} texture in the EXE at {r[1]}"
        elif size.get(r[1]) != want:
            yield f"survey row {r[0]}: {r[1]} is {size.get(r[1])}, not {want}"


def embedded_headers(exe):
    """(address, w, h) of the EXE's textures: the ones the embedded-file pointer table names."""
    import tex
    lo, hi = (a - tex.EXE_BASE for a in (0x800646DC, 0x80064A60))
    named = {p for (p,) in struct.iter_unpack("<I", exe[lo:hi])}
    for off, w, h in tex.exe_textures(exe):
        if off + tex.EXE_BASE in named:
            yield off + tex.EXE_BASE, w, h


def problems():
    unpack()
    return [*check_docs(), *check_text(), *check_graphics()]


def main():
    bad = problems()
    for b in bad:
        print("FAIL", b)
    print("recon check", "FAILED" if bad else "ok")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
