# Skill gotchas

One line each: the skill reference file it belongs in, then the fact. A retro greps this across repos.

- `emulator-qa.md` §PCSX-Redux: `emu.py --selfcheck` fails at its default 900 frames on this game (still on the BIOS/logo, so Start changes nothing); `--mash-key start --frames 2400` passes.
- `setup.md` (GUI keyboard check): the PCSX-Redux qa-2 window ignores WM_KEYDOWN posted without focus. An automated check needs `humanqa.bring_to_front(pid)`, a real key event while the window is in front, and a Lua `pad.getButton` listener; load a savestate past the logos first.
- `references/pipeline.md` §Checks: test modules run as separate processes side by side (`tools/check.py`) keep the pre-commit hook short.
- `references/platform-ps1.md` §Text: a game can ship its whole script as 1bpp bitmaps of the BIOS kanji font (offset 0x66000 of scph5500.bin). Comparing each cell with the BIOS glyphs decodes it exactly, no OCR needed.
- `references/pipeline.md` §Recon: a blind scan for small record lists finds many chance matches. Keep only addresses the EXE refers to, and count lui+addiu, lui+load offset, and a small addiu off a pointer already built; leaving one form out silently loses real lists.
- `emulator-qa.md` §Debug tool: a scene machine with a return stack gives the cleanest warp. While the boot's own fade runs, replace the {scene, step} it will pop: the game does all the loading itself, and no code is patched.
- `emulator-qa.md` §Debug tool: a warped scene with black or missing letters usually lacks graphics that the scene before it loads. Enter one scene earlier and jump over its waits, rather than poking draw modes.
- `emulator-qa.md` §PCSX-Redux: code the emulator has already run ignores Lua pokes. To change a function's answer during a run, patch it once at the start to return a RAM byte, then poke the byte; keep the load out of jr's delay slot (load delay).
- `emulator-qa.md` §PCSX-Redux: there is no pad in port 2, and `slots[2]` presses do nothing. Reach two-player screens with the game's "player 2 is the computer" flag.
- `emulator-qa.md` §Debug tool: when the font is known, match glyph bitmaps in the proof shots instead of trusting "not blank": it caught scenes whose text never drew, and a kanji the game corrects at run time. For a scene, test only the page expected (3 s for 139 shots, against 40 s for all pages).
- `emulator-qa.md` §Debug tool: a goal of "scene and step reached" is not enough where one step shows many texts; compare the script pointer in RAM with the text wanted too.
- `references/platform-ps1.md`: files can also be compiled into the EXE, and that copy is the one used while the disc file sits unreferenced. Search the EXE for each disc file's bytes before editing the disc file.
- `references/pipeline.md` §Extract: test the coverage scan by hiding one known text of each kind from it (`tests/test_extract.py`). That showed the Shift-JIS scan missed the very title it was written for, because padding diluted the ratio.
- `references/platform-ps1.md` §Text: a game without any character codes still has one Shift-JIS string, the memory card title ("SC" header, bytes 4-67). Search for `53 43 1x`.
- `references/pipeline.md` §Extract: where a script types text cell by cell, compare its counts with the length of every extracted line. It proves pages and scripts are paired right, and finds the original's own cut-off lines.
- `references/pipeline.md` §Recon: a chance match in a record scan can also hide a real list, by claiming its records first. Reject matches on impossible field values before marking anything as seen.
- `references/pipeline.md` §Identity: right after the identity build, also boot a disc whose files have all moved and grown, and compare warped scenes with the original by hash. It settles early whether text files may grow. Small differences can be load timing: look for the same one in the original's own proof shots first.
- `references/platform-ps1.md`: an entry of a texture table with no name can still be in use for its VRAM placement (stage backgrounds went through four "dead" ones). Prove a free entry by comparing every scene's picture with the original's after using it.
- `references/platform-ps1.md`: check the size of every sprite cell before drawing into a sheet: the last column and row of a 256 x 256 sheet were 15 px, and letters there lost a column.
- `references/emulator-qa.md` §Debug tool: "scene reached" stays green while the pictures are wrong. Compare each warp's shot with the original disc's, text pixels left out (`tools/debug/same_art.py`): 48/48 warps passed with every background broken.
- `references/pipeline.md` §Marker: fill lines to the limit and end them with a mark, then find each line's exact pixels in the shots instead of reading sheets. It found per-page offsets, cursor frames over the text and a page typed by its own code that no extractor rule knew.
- `references/pipeline.md` §Marker: a string viewer types pages with its own scripts, so it proves the glyphs, not the game's scripts. Play every scene to its end too (`tools/debug/walk.py`).
- `references/pipeline.md` §Marker: blank sprite cells do not erase the sprite of the list drawn before; redraws in place need the slots cleared first.
- `references/emulator-qa.md`: a warp can skip a screen that loads what the next one shows (the options use the main menu's letters). Enter such screens the way a player does.
- `assets/story-reviewer-brief` / `scripts/qa_gate.py verdict`: a report that writes "None. Nothing gives the secret away." under Critical or Important counts as an issue, though its assessment says ok. Tell the reviewer that an empty level holds exactly the line `None.`
- `references/translation.md` §Story pass: Minor findings never run out (each round finds about ten new ones). Fix Critical/Important plus the cheap Minors, rerun until ok, leave the rest to the polish pass.
- `references/graphics.md`: outline fonts scaled below about 11 px caps break up; use the bitmap game font there, and keep .ttf faces for larger lettering.
- `references/graphics.md`: store redraws as "changed pixels only" pictures (index + alpha): the repo then holds no original art, and a check can fail on any pixel changed outside the text.
- `references/emulator-qa.md`: graphics that only a rare event shows can be put on screen by filling a free sprite slot from Lua in a running match (`tools/debug/sprites.lua`). Take the savestate from the same build: it carries the old textures.
