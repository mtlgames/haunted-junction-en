# Text

Two systems. Neither stores character codes: dialogue is pre-drawn bitmaps, menus are one sprite per letter. A search
for Shift-JIS in the EXE finds only noise.

## Encoding A: dialogue (.KNJ bitmaps)

- A .KNJ file is a run of 16x15 1bpp cells, 30 bytes each, 16 cells (480 bytes) to a line. At most 16 lines per file.
  **verified**: every cell of all 93 files equals a glyph of the PS1 BIOS kanji font (BIOS offset 0x66000), apart from
  three hand-drawn kanji (憑 璧 晰, in `tools/krom.py` EXTRA). `python -X utf8 tools/krom.py FILE..` prints the text.
- So there are no control codes, no terminators and no pointers inside a file.
- Files: HARU/MUTS/KAZU = the three leads' stories, OPDM = opening crawl, ASDM = how-to-play demos, OPPR = character
  profiles, CAST and STAF = credits.
- 1,195 non-blank lines, 13,221 characters. Longest line: 14 cells (224 px); the opening crawl has one of 16.

### Drawing

F_80039E84(page, side) -> F_80039F0C per record: loads the file to 0x801D33F8 (cached file number at 0x80136A88),
expands each cell to 4bpp with a blank 16th row (F_8003A110), uploads to VRAM x 320-383, y = 16 x dest + 256 x side, so
256 px wide. `side` 0/1 picks one of two strips. **verified** by the menu/demo VRAM dumps. The scene then shows the strip
as 16x16 quads and types the text out cell by cell.

**Consequence:** a line is just a 256 x 15 px picture. English can be drawn proportionally into it with no font or
engine hack; only the box width, the line count and the per-cell reveal limit it.

## Pointer format A: message pages

A page is a list of 4-byte records ended by 0xFF: `{file, first line, line count, destination line}`.

| file byte | Meaning |
|---|---|
| 00-58 | copy lines of .KNJ number n (table 0x800794B8) |
| FD, FC | draw one glyph of the EXE over a cell: 遥 (0x8007961C) / a heart (0x8007963C); count = column, dest = row |
| FE | clear `count` lines from `dest` |

The files spell Haruto's name 北城晴都 and FD corrects it to 遥 at run time, in the four pages that show it; hearts sit on
blank cells. **An English page must leave FC and FD out**, or they stamp a glyph over the English line (then draw hearts
in the English bitmap itself).

**verified**: `tools/pages.py` finds 173 pages through real references (pointer words and code) in 0x800654xx-0x8007C8xx,
and they show 1,087 of the 1,195 lines.

- One page mixes lines of several files, and one line serves several pages and even several characters. Translate by
  page, then draw each page its own lines; do not translate file by file.
- F_80038CEC(…, page struct) takes the side in the first byte, the page starts at +1. 23 callers.
- The other callers of F_80039E84 (22 in all) read pointer tables indexed by the chosen character at 0x80136940, such as
  0x80078AB8, 0x80078CA8, 0x8007A768, 0x8007A7C0, 0x8007A8D8, or a fixed page.
- 108 lines are shown by no page (`tools/pages.py --coverage` lists them): old prologue drafts (OPPR04-06) and cut lines
  in HARU02, HARU06, MUTS01, MUTS07-09, MUTS0D, KAZU04, KAZU0A-0D, KAZU11. **guess** that they are unused: a page address
  built in some other way would be missed, so check again with the marker build.

## Encoding B: menus and system text (sprites)

- Animation table 0x800737DC, 917 x 8 bytes {definition pointer, texture index, …}. A letter is one animation.
  - 0xF8 + cell = TEX2/KANA.TEX, 16x16 cells (`tbl/kana_cells.txt`; cell 0xFF is the Ｌ of SELECT);
  - ids 89-187 = the menu font inside the EXE at 0x80088B80 (A-Z, digits, some kana);
  - ids 116-138 = labels in CNFG/PAD2.TEX.
- Word table 0x80076D78: 130 pointers (entry 114 is null) to strings of u16 animation ids ended by 0xFFFF; id 0 is a
  space. Strings sit at 0x800766F0-0x80076D78. F_80032954(word, x, y, slot, depth, attr) draws one at a fixed 16 px pitch.
- Words 67-69 are the ready-made English pictures EASY / NORMAL / HARD CLEAR.

## Pointer format B: spawn lists

F_80032710 reads 12-byte records of s16 `{id, x, y, slot, depth, attr}` ended by id -1; -2 skips a record; bit 15 set
means word `id & 0x3FFF`, otherwise one sprite. **verified**: `tools/spawn.py` prints 91 referenced lists, and the main
menu, 1P/2P, character, level and option screens match what the emulator shows. (Runs at y 0-1 in its output are chance
matches in front of a real list.)

Words drawn from code instead of a list: 0x800335D4 (word 108), 0x8003CF5C (word 20), 0x8003DBB8 (words 21-32, the 2P
character names, x table 0x80079D20), 0x80045128 (word 127), 0x80045214 (word 110). Words 38-50 (place names), and 65 (ＤＡＴＡ)
are in no list found yet; words 1, 3 and 19 look like parts of others. Words 115-120 are the three "you can now pick me"
messages of scene 33, two words each, picked by difficulty (`scenes.md`). Look for their use in phase 4.

**Consequence:** the 16 px pitch makes English twice as wide as it needs to be. Options for phase 5: a per-letter width
table inside F_80032954, or whole English words drawn as sprites in the KANA texture space.

## Text ranges

| Range | What |
|---|---|
| MSG*/*.KNJ and the 20 embedded copies (`disc.md`) | all dialogue |
| 0x800654B4-0x8007C8C0 | page lists, their pointer tables, spawn lists |
| 0x800766F0-0x80076F80 | menu word strings and their pointers |
| textures | see the survey in `graphics.md` |
