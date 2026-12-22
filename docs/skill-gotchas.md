# Skill gotchas

One line each: the skill reference file it belongs in, then the fact. A retro greps this across repos.

- `emulator-qa.md` §PCSX-Redux: `emu.py --selfcheck` fails at its default 900 frames on this game (still on the BIOS/logo, so Start changes nothing); `--mash-key start --frames 2400` passes.
- `setup.md` (GUI keyboard check): the PCSX-Redux qa-2 window ignores WM_KEYDOWN posted without focus. An automated check needs `humanqa.bring_to_front(pid)`, a real key event while the window is in front, and a Lua `pad.getButton` listener; load a savestate past the logos first.
- `references/pipeline.md` §Checks: test modules run as separate processes side by side (`tools/check.py`) keep the pre-commit hook short.
- `references/platform-ps1.md` §Text: a game can ship its whole script as 1bpp bitmaps of the BIOS kanji font (offset 0x66000 of scph5500.bin). Comparing each cell with the BIOS glyphs decodes it exactly, no OCR needed.
- `references/pipeline.md` §Recon: a blind scan for small record lists finds many chance matches. Keep only addresses the EXE refers to, and count lui+addiu, lui+load offset, and a small addiu off a pointer already built; leaving one form out silently loses real lists.
- `references/platform-ps1.md`: files can also be compiled into the EXE, and that copy is the one used while the disc file sits unreferenced. Search the EXE for each disc file's bytes before editing the disc file.
