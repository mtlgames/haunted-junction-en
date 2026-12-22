# Skill gotchas

One line each: the skill reference file it belongs in, then the fact. A retro greps this across repos.

- `emulator-qa.md` §PCSX-Redux: `emu.py --selfcheck` fails at its default 900 frames on this game (still on the BIOS/logo, so Start changes nothing); `--mash-key start --frames 2400` passes.
- `setup.md` (GUI keyboard check): the PCSX-Redux qa-2 window ignores WM_KEYDOWN posted without focus. An automated check needs `humanqa.bring_to_front(pid)`, a real key event while the window is in front, and a Lua `pad.getButton` listener; load a savestate past the logos first.
- `references/pipeline.md` §Checks: test modules run as separate processes side by side (`tools/check.py`) keep the pre-commit hook short.
