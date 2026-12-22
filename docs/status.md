# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started).
- **Done:**
  - Phase 0, setup.
  - Phase 1, recon: `docs/re/` has the disc and EXE map, both text systems, the pointer formats, free space, the graphics survey (15 rows, 13 to redraw) and the English name sources. `tools/recon_check.py` checks the notes against the disc. No earlier patch was found.
  - Phase 2, debug tool: `docs/re/scenes.md` has the scene machine, the variables, the typing scripts and the memory card. From a cold boot, `tools/debug/` reaches 195 scenes (every menu, opponent, ending, credits page and card message), loads edited saves, and shows any of the 173 dialogue pages and 129 menu words in the game's own box. `tools/debug/check_debug.py` proves it in 2 minutes; shots in `work/states/scenes/` and `work/qa/viewer/`.
  - Phase 3, identity build: `tools/build.py` unpacks the disc fresh, runs the functions in `EDITS` (none yet) on the files, and repacks. With no edits the result is byte-identical (`--identity`). `tests/test_build.py` also proves that growing one file changes only that file. Files may move and grow without harm in game (`docs/re/disc.md`, free space).
  - Phase 4, extract: `script/` (format: `docs/script-format.md`) holds 173 dialogue pages in story order, with speaker, text boxes and voice clips, 129 menu words, 16 loose letter groups and the memory card title. `tools/extract.py --check` encodes it back: all 93 .KNJ files, their 20 EXE copies, and every page, typing script, word and word list in the EXE come out byte-identical, and nothing left over in the EXE's data region reads as text (`tools/textmap.py`).
- **Next:** phase 5: decide how to draw English in both systems, then a marker build where every entry of `script/` shows its id, and measured boxes for every text group (`boxes.py`).
- **For later phases:**
  - Phase 5: dialogue is 256 px wide bitmaps, so English can be drawn proportionally without a new font engine, but each typing script counts the cells of its lines and must be rewritten, and English pages must leave out the FC and FD records (they stamp a kanji or a heart over the line).
  - Phase 5: menus are one 16 px sprite per letter; they need the engine work. Japanese phrases are split over several words and loose letters (メモリーカード + を + さしこんで下さい。), so an English screen needs its own list, not a word-by-word swap.
  - Phase 5: the memory card title takes full-width Shift-JIS only, 32 characters.
  - Phase 5: the viewer reads line lengths from the original disc; feed it the English ones.
  - Phase 5: the marker build should confirm that menu words 1, 3, 19, 38-50 and 65 never show.
  - Phase 6: the story differs by difficulty. Easy skips the Treasury Committee and Yamiko, normal skips Yamiko, and each has its own ending.
  - Phase 6: one line serves all three leads (`8007A9C4`), and the original never types the last line of `8007AAB4`; English can show it.
  - Phase 8: no warp for practice mode with two characters or the full-auto demo; their texts are the same as in other scenes.
  - 20 dialogue files are used from inside the EXE, not from the disc (`docs/re/disc.md`).
  - 260 of the 476 voice clips play outside the dialogue boxes. Nobody has listened to them, so whether any says something that needs text is open.
- **Open bugs:** none.
- **Waiting on the user:** nothing that stops work. Two spellings can still be changed before phase 6: 理事長 is "the Chairman" (some English sources say "principal"), and 青はんてん姐さん has no English source, so "Blue Hanten Nee-san" is our own.
