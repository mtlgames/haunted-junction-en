# Disc, EXE and memory

RAM address of EXE file offset 0 is **0x8000F800** (the 0x800-byte header loads nothing; the program loads at
0x80010000, 0x127000 bytes, up to 0x80137000). Entry 0x800127DC, gp 0x801367B0, stack 0x801FFFF0. **verified** (header,
and every table below reads correctly with it). `tools/mdis.py` writes an annotated disassembly to `work/re/exe.asm`.

## Files

| Where | What | State |
|---|---|---|
| `SLPS_006.68` | the only program (no overlays); holds all menu text, page lists, palettes, 51 textures and 20 .KNJ files | verified |
| `MSG* /*.KNJ` | 93 pre-drawn dialogue files (`text.md`) | verified |
| `BG CHARA* CNFG DE END TEX2 /*.TEX` | 186 uncompressed textures (`graphics.md`) | verified |
| `XA/V00-V1D.XAS` | voices: 30 groups x 16 interleaved channels (12 in V1D) = 476 clips, 4-bit mono 37.8 kHz | verified from sector subheaders |
| `DMY/V00-V02.XAS` | padding: byte-identical copies of XA/V00-V02 (43 MB) | verified (`cmp`) |
| `SEQ/ SND/` | sequenced music and sound banks | guess (by name) |

No movie file on the disc.

## File tables

- .KNJ name table: 0x800794B8, 89 pointers (the index is the file number in a page record). Value 1 = the copy inside
  the EXE is used. **verified** (`tools/pages.py`).
- Texture table: 0x80075B54, 189 x 12 bytes: name pointer (1 = inside the EXE, 0 = none), VRAM page, u, v, 8bpp flag.
  F_8002B554(id) loads one. **verified** against a VRAM dump of the menu.
- Pointers to the embedded copies: 12-byte records from about 0x800646DC to 0x80064A48. **verified** for the addresses
  in them; the other fields are not read yet.
- At boot F_800154A8 looks every name up in the CD directory and stores {position, size, pointer} at 0x8013741C;
  F_8001575C(category, index, dst) loads (category 1 = .KNJ). **verified** in the disassembly. Sizes come from the
  directory, so a rebuilt disc may hold longer files without a table edit.
- Dead entries: the EXE names MSG3/OPPR0A, 0B, 0C and BG/ST01A, ST01B, which are not on the disc; no page uses them.
- Dead files: MSG/HARU0D and MSG3/ASDM01-06 are in no table. Leave them alone.

## Embedded copies (edit these, not the disc file)

All 20 match their disc file byte for byte (`tools/recon_check.py`):
HARU06 800EDA90, HARU07 800E8270, HARU08 800EA070, HARU09 800EBE70, MUTS07 800F30D0, MUTS09 800EF890, MUTS0A 800F1690,
KAZU09 800FA330, KAZU0D 800F4ED0, KAZU0E 800F6CD0, KAZU0F 800F8710, OPPR01 800FBB90, OPPR02 800FD210, OPPR03 800FEA70,
OPPR07 801000F0, OPPR08 801013B0, OPPR09 80101EF0, OPPR0D 80102DF0, OPPR0E 80104470, OPPR0F 80105AF0.

## Free space

- **Disc:** 197 MB used, so files can grow freely when the image is rebuilt with `mkpsxiso`.
- **Moved and grown files are safe.** With every .KNJ zero-padded to 0x8000 bytes, and so almost every file moved, the
  title, a match, a match win and the opening gave the same final frame as the original, pixel for pixel. Talk scenes
  can differ by one black row at the top of the portrait (x 16-111, y 0): that is timing, the original disc shows the
  same row in many of its own talk scenes. **verified** (cold boots of 5 scenes).
- **.KNJ files on disc:** a page record's line number is one byte and the load buffer is 0x8000 bytes (0x801D33F8, the
  converted pixels start right after it), so a file can grow from 16 lines to 68. The buffer size is read from the code
  and loading 0x8000-byte files works (**verified**); showing a line above 16 is **untested**.
- **EXE:** no run of zeros is proven free; the long ones lie inside textures. The way to get space is the 126,720 bytes
  of embedded .KNJ (0x800E8270-0x80107170): point an entry of the name table at its disc path instead of 1 and its copy
  is unused. **guess**: needs a test that those scenes may read the CD at that moment.
- **RAM:** 0x801E7A8C-0x801FFAF8 (96 KB) stayed zero in four dumps (prologue/story intro, options, 2P character select,
  title). **guess**: the stack grows down from the top, and stages were not dumped.

## Voices

F_80015B08(group, channel) plays a clip; 25 callers, most reading (group, channel) byte pairs from a scene table.
A sound test left in the code prints `voice on grp=%d channel=%d` (0x800111E0, inside F_80031B5C), `se test`, `bgm test`.
The typing scripts play the story clips (F9 group channel, `scenes.md`; 219 calls), each while its own box types. The
`voice` field of `script/` pairs them with the text: 216 of the 476 clips. Open: whether the other 260 (matches, menus,
unused) say anything that needs text. No clip has been listened to. There is no movie to subtitle.
