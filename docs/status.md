# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (not started).
- **Done:**
  - Phase 0, setup.
  - Phase 1, recon: `docs/re/` has the disc and EXE map, both text systems, the pointer formats, free space, the graphics survey (15 rows, 13 to redraw) and the English name sources. `tools/recon_check.py` checks the notes against the disc. No earlier patch was found.
  - Phase 2, debug tool: `docs/re/scenes.md` has the scene machine, the variables, the typing scripts and the memory card. From a cold boot, `tools/debug/` reaches 195 scenes (every menu, opponent, ending, credits page and card message), loads edited saves, and shows any of the 173 dialogue pages and 129 menu words in the game's own box. `tools/debug/check_debug.py` proves it in 2 minutes; shots in `work/states/scenes/` and `work/qa/viewer/`.
  - Phase 3, identity build: `tools/build.py` unpacks the disc fresh, runs the functions in `EDITS` (none yet) on the files, and repacks. With no edits the result is byte-identical (`--identity`). `tests/test_build.py` also proves that growing one file changes only that file. Files may move and grow without harm in game (`docs/re/disc.md`, free space).
- **Next:** phase 4, extract: choose the text format for `script/`, write the extractor for the .KNJ pages and the EXE's menu words, and a roundtrip test that gives the original bytes back and covers every text range. `tools/pages.py`, `tools/krom.py` and `tools/spawn.py` already read all of it.
- **For later phases:**
  - Phase 4: the scene tables and scripts in `docs/re/scenes.md` say who speaks each page, against whom, and which voice clip plays with it (script byte F9).
  - Phase 5: dialogue is 256 px wide bitmaps, so English can be drawn proportionally without a new font engine, but each typing script counts the cells of its lines and must be rewritten, and English pages must leave out the FC and FD records (they stamp a kanji or a heart over the line).
  - Phase 5: menus are one 16 px sprite per letter; they need the engine work.
  - Phase 5: the viewer reads line lengths from the original disc; feed it the English ones.
  - Phase 6: the story differs by difficulty. Easy skips the Treasury Committee and Yamiko, normal skips Yamiko, and each has its own ending.
  - Phase 8: no warp for practice mode with two characters or the full-auto demo; their texts are the same as in other scenes.
  - 20 dialogue files are used from inside the EXE, not from the disc (`docs/re/disc.md`).
  - 108 dialogue lines look unused; confirm with the marker build.
- **Open bugs:** none.
- **Waiting on the user:** nothing that stops work. Two spellings can still be changed before phase 6: 理事長 is "the Chairman" (some English sources say "principal"), and 青はんてん姐さん has no English source, so "Blue Hanten Nee-san" is our own.
