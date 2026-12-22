# Skill gotchas

One line each: the skill reference file it belongs in, then the fact. A retro greps this across repos.

- `emulator-qa.md` §PCSX-Redux: `emu.py --selfcheck` fails at its default 900 frames on this game (still on the BIOS/logo, so Start changes nothing); `--mash-key start --frames 2400` passes.
