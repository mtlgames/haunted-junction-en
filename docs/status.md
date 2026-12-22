# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (not started).
- **Done:**
  - Phase 0, setup.
  - Phase 1, recon: `docs/re/` has the disc and EXE map, both text systems, the pointer formats, free space, the graphics survey (15 rows, 13 to redraw) and the English name sources. `tools/recon_check.py` checks the notes against the disc. No earlier patch was found.
  - Phase 2, debug tool: `docs/re/scenes.md` has the scene machine, the variables, the typing scripts and the memory card. From a cold boot, `tools/debug/` reaches 205 scenes (every menu, opponent, ending, credits page and card message), loads edited saves, and shows any dialogue page or menu word in the game's own box. `tools/debug/check_debug.py` proves it.
  - Phase 3, identity build: with no edits, `tools/build.py --identity` gives the original disc back byte for byte.
  - Phase 4, extract: `script/` (format: `docs/script-format.md`) holds 173 dialogue pages, the menus and the memory card title; `tools/extract.py --check` encodes the original side back byte-identical.
  - Phase 5, engine and marker build: English is drawn proportionally in Ark Pixel 12 px, with an outline, in dialogue and menus; how: `docs/re/english.md`. The build wraps lines, rewrites the typing scripts and stops when a text does not fit. On the marker disc every text (1,467 dialogue lines, 97 menu phrases) was found whole, pixel by pixel, in the game, every rewritten script was played to its end, and the pictures of all 205 scenes match the original's. `tools/marker_check.py` proves it. Measured widths: `docs/boxes.tsv`.
- **Next:** phase 6: batches (`batches.py`), translation by parallel agents, story pass; beside it, the redraws of `docs/re/graphics.md`. Rules for writing the English (boxes, widths, `|`): `docs/script-format.md`.
- **For later phases:**
  - Phase 6: `build/haunted_en.bin` shows ids until `en` is filled; `build.py --qa ID=TEXT` tries one text.
  - Phase 6: the story differs by difficulty. Easy skips the Treasury Committee and Yamiko, normal skips Yamiko, and each has its own ending.
  - Phase 6: one line serves all three leads (`8007A9C4`), and the original never types the last line of `8007AAB4`; English can show it.
  - Phase 6: the memory card title takes full-width Shift-JIS only, 32 characters.
  - Phase 6: `w103` stands under CONTINUE: how many continues are left ("2 LEFT").
  - Phase 9: the release must carry `fonts/ark-pixel-OFL.txt`.
  - Phase 8: no warp for practice mode with two characters or the full-auto demo; their texts are the same as in other scenes.
  - Menu words 1, 3, 19, 38-50 and 65, the menu at 80079A64 and dialogue page 800654BC are in nothing the game draws: not translated, except the page.
  - 260 of the 476 voice clips play outside the dialogue boxes. Nobody has listened to them, so whether any says something that needs text is open.
- **Open bugs:** none.
- **Waiting on the user:** nothing that stops work. Two spellings can still be changed before phase 6: 理事長 is "the Chairman" (some English sources say "principal"), and 青はんてん姐さん has no English source, so "Blue Hanten Nee-san" is our own. The agent's own choices of phase 5 (font, outline, demo pace) are A1-A5 in `docs/decisions.md`.
