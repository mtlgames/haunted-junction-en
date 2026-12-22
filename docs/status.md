# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator (not started).
- **Done:**
  - Phase 0, setup.
  - Phase 1, recon: `docs/re/` has the disc and EXE map, both text systems, the pointer formats, free space, the graphics survey (15 rows, 13 to redraw) and the English name sources. `tools/recon_check.py` checks the notes against the disc. No earlier patch was found.
  - Phase 2, debug tool: `docs/re/scenes.md` has the scene machine, the variables, the typing scripts and the memory card. From a cold boot, `tools/debug/` reaches 205 scenes (every menu, opponent, ending, credits page and card message), loads edited saves, and shows any dialogue page or menu word in the game's own box. `tools/debug/check_debug.py` proves it.
  - Phase 3, identity build: with no edits, `tools/build.py --identity` gives the original disc back byte for byte.
  - Phase 4, extract: `script/` (format: `docs/script-format.md`) holds 173 dialogue pages, the menus and the memory card title; `tools/extract.py --check` encodes the original side back byte-identical.
  - Phase 5, engine and marker build: English is drawn proportionally in Ark Pixel 12 px, with an outline, in dialogue and menus; how: `docs/re/english.md`. The build wraps lines, rewrites the typing scripts and stops when a text does not fit. On the marker disc every text (1,467 dialogue lines, 97 menu phrases) was found whole, pixel by pixel, in the game, every rewritten script was played to its end, and the pictures of all 205 scenes match the original's. `tools/marker_check.py` proves it. Measured widths: `docs/boxes.tsv`.
  - Phase 6, translation: all 272 entries of `script/` are in English. Five independent batch reviews (no Critical; their findings applied, the batches not reviewed a second time) and a story pass on six chapters, repeated until every chapter was `ok`. All 15 graphics rows are redrawn or kept (`tools/gfx.py`, `gfx/`, `docs/re/graphics.md`), are on the disc and were seen in the game. `tools/translate_check.py` proves it; the review verdicts are in `work/qa/story/`, on this machine only.
  - Phase 7, insert and check: `tools/check.py` (12 s) now also builds the English disc, unpacks it and reads it back (`tools/insert_check.py`): only the 69 expected files differ, every changed EXE byte was written on purpose into a place that may change, no pointer is stale, and every page, script, menu phrase and picture leads to the pixels of its English. `tests/test_insert.py` breaks the build in 15 ways and sees each one reported. The cold-boot smoke passes, and a Shift-JIS scan of the EXE finds no Japanese. The check can't see how a scene looks, nor text nobody extracted. The marker disc is still byte-identical to the one phase 5 passed.
- **Next:** phase 8: tour the English build with the debug tool, sheets to visual-QA reviewers, verdicts for `qa_gate.py`.
- **For later phases:**
  - Phase 8: `build.py --qa ID=TEXT` tries one text. The story pass left 11 Minor wording points in `docs/polish.md`; a changed line needs `batches.py chapters` and `tools/review.py --story` again.
  - Phase 8: chain, cross and surround labels show only in real matches, "Guarded!" and the Chairman's badge message in no warp; `tools/debug/sprites.lua` puts them on screen.
  - Phase 8: `tools/debug/same_art.py` now has to expect the redrawn pictures on an English build.
  - Phase 8: the story differs by difficulty. Easy skips the Treasury Committee and Yamiko, normal skips Yamiko, and each has its own ending.
  - Phase 9: the release must carry the licences of all five fonts, `fonts/*OFL.txt` (`docs/fonts.md`).
  - Phase 8: no warp for practice mode with two characters or the full-auto demo; their texts are the same as in other scenes.
  - Menu words 1, 3, 19, 38-50 and 65, the menu at 80079A64 and dialogue page 800654BC are in nothing the game draws: not translated, except the page.
  - 260 of the 476 voice clips play outside the dialogue boxes. Nobody has listened to them, so whether any says something that needs text is open.
- **Open bugs:** none.
- **Waiting on the user:** nothing that stops work. Open to change at any time: 理事長 is "the Chairman" (some English sources say "principal"); "Blue Hanten Nee-san" is our own name for 青はんてん姐さん; eight staff names in the credits have no source for their reading and are best guesses (list: `glossary.md`, Credits). The agent's own choices are A1-A10 in `docs/decisions.md`.
