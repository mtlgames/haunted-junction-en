# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). No build yet (`tools/build.py` comes in phase 3).
- **Done:** phase 0, setup: emulator, BIOS and disc tools fetched, selfcheck ok (input reaches the game, Lua runs), guard and pre-commit hooks proven, boot route to the title screen.
- **Next:** phase 1. Leads from unpacking the disc into `work/disc/tree/` (`dumpsxiso`, see AGENTS.md); none verified beyond the listing:
  - Text is probably in `MSG/ MSG2/ MSG3/ MSG4/*.KNJ` (93 files, ~730 KB) plus strings in the EXE `SLPS_006.68` (1,210,368 bytes; the disc has no overlay files).
  - Graphics: `*.TEX` in `BG CHARA CHARA2 CHARA3 CNFG DE END TEX2`. Music `SEQ/` and `SND/`; voices or streams `XA/*.XAS` (30 files, 146 MB); `DMY/*.XAS` is probably padding. No `.STR` movie on the disc.
  - Japanese seen on a cold boot: prologue crawl, how-to-play demo with a text box, title logo and its subtitle banner (聖徒会バッジを追え!), the copyright line. "NOW LOADING" and "PUSH START" are already English.
  - Sibling repo `../bakumatsu-roman-gekka-no-kenshi-en` is a finished PS1 project to borrow tools from.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
