# Reverse-engineering notes

One file per subsystem. Mark every finding with how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise. `python -X utf8 tools/recon_check.py` checks the
main claims against the disc.

| File | Covers | State |
|---|---|---|
| `disc.md` | files, file tables, embedded copies, free space, voices | verified, free space partly guessed |
| `text.md` | both text systems, page lists, spawn lists, text ranges | verified, except the use of a few words |
| `scenes.md` | scene numbers, variables, typing scripts, saves, the debug tool | verified |
| `graphics.md` | .TEX format, palettes, survey of Japanese in textures | verified |
| `english.md` | how the English build draws both text systems, letter sheets, EXE space | verified |
| `sources.md` | earlier patches, official English names | from the web, 2026-12-22 |

| Tool | Prints |
|---|---|
| `tools/krom.py` | the text of .KNJ files; `tools/knj_view.py` renders them |
| `tools/pages.py` | every message page with its text; `--coverage`: lines no page shows |
| `tools/spawn.py` | every menu and system screen's words with positions |
| `tools/textmap.py` | what every byte of the EXE's data region is, and anything unclaimed that reads as text; `--gaps`: the rest |
| `tools/extract.py` | writes `script/`; `--check`: `script/` gives the original bytes back |
| `tools/tex.py` | textures: list, PNG, sheet, the copies in the EXE |
| `tools/gfx.py` | the redrawn graphics: `make` draws them, `view` shows before and after, `check`; the build inserts `gfx/*.png` |
| `tools/insert_check.py` | the finished English disc read back: files and EXE bytes changed, stale pointers, every text's pixels |
| `tools/debug/sprites.lua` | any sprite or sprite list on top of a running match: graphics that only a chain or a win shows |
| `tools/mdis.py` | annotated disassembly -> `work/re/exe.asm` |
| `tools/scenes.py` | every scene's steps with their pages and word lists (it follows tables for 16 entries, so "reached by no scene" is not proof) |
| `tools/xref.py` | callers, variable uses, pointers and functions in `work/re/exe.asm` |
| `tools/lua/trace.lua` | scene and step changes during a run, plus chosen variables |
| `tools/prims.py` | GPU packets in a RAM dump made with `tools/lua/dumpram.lua` |
