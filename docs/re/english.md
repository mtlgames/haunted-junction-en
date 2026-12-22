# How the English build draws text

`tools/build.py` -> `tools/story.py` (dialogue), `tools/menus.py` (menus), `tools/exe.py` (EXE space, code),
`tools/asm/text.asm`. **verified** by `tools/marker_check.py`: every text found pixel by pixel in the game, and all other
picture parts as on the original disc in 205 scenes.

## Dialogue

- Each English line is a 256 x 15 one-bit picture in a .KNJ file. Every page gets lines of its own, in the file it read
  first, so its record is just `{file, first line, lines, 0}`; the kanji and heart stamps (FD, FC) are gone.
- The typing scripts get the English cell counts. Voices, waits and calls stay. A script that grows moves to the free
  area and its pointers follow. Extra boxes: `FD FC`, or `F8 F7` where the script goes on by itself (demos).
- Lines break as late as they can, unless the last one would be shorter than 0.3 of the box: then the lines are evened
  out (`font.wrap`, ruling A8). A `\n` in the script always breaks.
- 0x8007975C (opening, the three portraits) has no such script: one count byte for each line, `LINE_COUNTS` in
  `tools/textmap.py`.
- The outline: F_80039F0C calls `expand_cell` instead of F_8003A110. It writes colour 2 around the white pixels, and
  colour 2 of the four text palettes (0x80075484), unused before, is dark.
- F8's timer is 90 frames, not 30 (0x800239FC): the demos go on without a button, and English takes longer to read.

## Menus

- A phrase is a picture cut into 16 x 16 cells of a letter sheet; its cells become a new word (or sit directly in the
  sprite list). Equal cells are stored once and empty ones are id 0, which draws nothing.
- **The last column of the sheet is 15 px wide and the last row 15 px high** (animations 0xF8 + cell): 225 of the 256
  cells are usable.
- One sheet can't hold everything, so there are three, all in the place of KANA (VRAM page 0x15): TEX2/KANA.TEX (title,
  main menu, options, how-to), END/EDLI.TEX (save, load, card), CHARA3/P_KAO.TEX (character select, after the credits,
  last save). The last two files are on the disc but the game only shows their copies inside the EXE. The byte 68 in the
  texture lists of those screens becomes 69 or 190.
- Texture records (0x80075B54): 69 was empty and is ours. **26-29 look dead but are not**: the stage backgrounds use
  their placement through F_80034150. Only the name of 26 is ours, and `load_texture` turns "texture 190" into 26's file
  at 68's place.
- The options screen loads no sheet. It shows what the main menu left, so a warp straight into scene 0C has no labels.
- Options, what each button does: slots 19-38, five for each label. The game cleared the last two of each after drawing
  the shorter list (types A and so on). `draw_labels` clears all twenty first instead.
- "NEXT (PUSH START)" and "EXIT (PUSH START)" (`place` = `original`) keep the original's letters: their KANA cells are
  copied into the new sheet, and the words point at the new cells.
- The headings of the versus selects stand 5 px higher (`menus.RAISED`); word 20's y is the immediate at 0x8003CF58.
- Credits: a page's picture is placed by the last record of the sprite list in front of the page. Nino-kun's and the
  Chairman's pages, with the portrait at the right (x 208), start at x 112 instead of 128 (`textmap.CREDITS_X`). The
  portraits load only when the credits follow an ending: a warp to a credits page shows the text alone.
- Blank cells of a phrase leave the sprite that was in the slot before. This matters only where a list is drawn again
  over another one, as above.
- Automatic slots (-1) are taken from 255 downwards.

## Continue

Scene 0x11 starts sprite slot 0x0B (0x80065708): CONTINUE, a countdown, and あと n 回, how many continues are left
(0x80136AE0, 3 at the start). Only the menu font is loaded there, so the English word is up to four of its capitals; the
number stands in front of it, clear of the countdown.

## EXE space

The 20 embedded .KNJ (0x800E8270-0x80107170) are addressed only by the records `{u16 1, u16 file, address, size}` from
0x800646FC. The build packs them anew and uses the rest: code first, then files, moved scripts, words and names. The
full marker build leaves 3 KB; short texts leave far more. Pages that read from an embedded file stay in one, because
the CD may be busy with a voice there.
