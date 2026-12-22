# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started). No build yet (`tools/build.py` comes in phase 3).
- **Done:**
  - Phase 0, setup.
  - Phase 1, recon: `docs/re/` has the disc and EXE map, both text systems, the pointer formats, free space, the graphics survey (15 rows, 13 to redraw) and the English name sources. `tools/recon_check.py` checks the notes against the disc. No earlier patch was found.
- **Next:** phase 2, `tools/debug/warp.lua` + `scenes.tsv`. Leads:
  - All text is found through `tools/pages.py` (173 dialogue pages) and `tools/spawn.py` (menus); the scene list should reach each page once.
  - F_80039E84(page address, side) draws any page, so the string viewer can call it with a chosen page.
  - 0x80136940 (byte) = chosen character, the index into most page tables. Scene steps are counters at 0x80136A44 (u16 each) that handlers add 1 to; what sets the scene itself is not found yet.
  - A leftover sound test (F_80031B5C, strings at 0x800111E0) plays any voice by group and channel.
  - Savestates of the original in `work/states/`: `title_jp`, `mainmenu_jp`, `option_jp`, `vs_charselect_jp`, `story_first_box_jp`. Main menu: down moves, circle picks.
- **For later phases:**
  - Dialogue is 256 px wide bitmaps, so English can be drawn proportionally without an engine hack (phase 5).
  - Menus are one 16 px sprite per letter; they need the engine work (phase 5).
  - 20 dialogue files are used from inside the EXE, not from the disc (`docs/re/disc.md`).
  - 108 dialogue lines look unused; confirm with the marker build.
  - The 476 voice clips have not been listened to or paired with their text.
- **Open bugs:** none.
- **Waiting on the user:** nothing that stops work. Two spellings can still be changed before phase 6: 理事長 is "the Chairman" (some English sources say "principal"), and 青はんてん姐さん has no English source, so "Blue Hanten Nee-san" is our own.
