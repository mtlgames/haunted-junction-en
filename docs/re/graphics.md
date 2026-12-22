# Graphics

## Format

- `.TEX`: 16-byte header (u32 width, 0, u32 height, 0), then raw pixels, 4bpp (low nibble first) or 8bpp. No compression,
  no palette. **verified**: all 186 files and the 51 copies in the EXE parse with exact sizes (`tools/tex.py`).
- Palettes are in the EXE from 0x8007C8C0 up to the first texture at 0x80088B80, 16 colours = 32 bytes. They are uploaded
  to VRAM from row 480 down. **verified** by looking up VRAM rows of four dumps in the EXE.
- Where a texture lands: table 0x80075B54 (`disc.md`). Sprite cut-outs: animation table 0x800737DC, frame record
  `{u, v, origin x, origin y, ?, w, h, 0, FFFFFFFF}`.
- For P_KAO and EDLI the game uses the copy in the EXE; the disc files are unreferenced.

## Survey: Japanese drawn as graphics

Every texture on the disc and in the EXE was rendered and looked at once. `Address` is a disc path or the EXE copy's RAM
address. All rows are to be redrawn (D5) unless Plan says otherwise. `tools/translate_check.py` wants every Plan to begin
with `done` or `keep`.

The redraws: `tools/gfx.py make` draws them from the disc's pictures and open fonts into `gfx/*.png`, which hold only the
changed pixels; the build puts them on the disc. Palettes: title 0x80088980, title background 0x80087080, badge message
0x8007CA80, magazine logo 0x80088820. The drawer ignores the frame records' origin bytes: a sprite's place is its top
left corner, except the combo labels, stars and digits, which the game centres by their size. So a wider cell needs only
new u, v and w. Combo labels appear only in real matches, not in the how-to demos.

| # | Address | Size | Japanese | Where it shows | Plan |
|---|---|---|---|---|---|
| 1 | CNFG/MEINT.TEX | 248x240 8bpp | logo じゃんくしょん in ghost lettering, plus the frames of its animated ん ghost | title | done: "Junction"; the ghost rises from the last n, the two wisps (the dakuten of じ) stay; HAUNTED was English |
| 2 | CNFG/MEINT.TEX | same | small plate ホーンテッド over HAUNTED | title | done: erased, it only gave the reading of HAUNTED |
| 3 | CNFG/FDAI.TEX | 200x24 8bpp | subtitle banner 聖徒会バッジを追え! | title | done: "Chase the Holy Student Council Badges!" |
| 4 | CNFG/TIBG1.TEX | 240x240 8bpp | ©夢来鳥ねむ/メディアワークス, left part, painted into the background | title, menus | done: "©Nemu Mukudori/MediaWorks" |
| 5 | CNFG/TIBG2.TEX | 80x240 8bpp | the right end of the same line | title, menus | done with row 4 |
| 6 | CNFG/PAD2.TEX | 240x160 4bpp | cells 移動選択公転円拡大縮小右回り左自転上下 | option screen | done by the menu engine (`english.md`) |
| 7 | TEX2/KANA.TEX | 256x256 4bpp | kana and kanji font | every menu and system message | done by the menu engine: a letter sheet |
| 8 | 0x80088B80 | 256x96 4bpp | kana and 練習用個はじめて in the menu font (A-Z and digits are there) | main menu, mode menus | done by the menu engine: its kana cells are not drawn any more |
| 9 | TEX2/CBA.TEX | 256x160 4bpp | バッジガード!, かくとく! | badge guard / badge won | done: "Badge", "Guard!" (it follows six badges too), "Won!" |
| 10 | TEX2/CBA.TEX | same | にの君の, 鏡子ちゃんの, 巨人君の, 花子さんの, 赤マント仮面の, 理事長の, 青はんてん姐さんの | badge won | done: "Nino-kun's" and so on, in wider cells (`FRAMES` in `tools/gfx.py`); reads "Nino-kun's / Badge / Won!" |
| 11 | TEX2/CBA.TEX | same | 聖 inside the badge | badge won | keep: emblem |
| 12 | 0x800D7550 (P_KAO) | 256x240 4bpp | portrait names にの君 鏡子 巨人君 花子 赤マント 姐さん 和御 遥都 睦月 委員会 やみ子 理事長 | stages, beside VS | done, all 12; VS moved up where a name needs the whole width |
| 13 | 0x8012C5DC | 256x32 4bpp | combo labels れんさ, くろす, かこみ | stages | done: "Chain", "Cross", "Surround", in wider cells |
| 14 | END/GAO.TEX | 136x64 4bpp | magazine logo 月刊 電撃コミックガオ! | credits | done: "Monthly Dengeki Comic GAO!" |
| 15 | 0x800C1AA0 | 32x32 4bpp | 聖 emblem | badge | keep: emblem |

Already English: SCORE, TIME, PAUSE, NEXT, COUNT, STOCK, READY, WIN, GAME CLEAR, CONTINUE?, STAGE, TRY AGAIN?, TIME OVER,
LOSE, VS, OPTION, TYPE A-E, NO DATA, the MediaWorks logo.

Seen but not readable as text, so left alone: the newspaper in the KAZUTA ending art and the book emblem in HARUED.

Not covered: text formed only while the game runs. The tours of phase 8 have to look for it.
