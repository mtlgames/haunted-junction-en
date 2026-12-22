# Scenes, typing scripts, saves

**verified** throughout by warping into the scenes and by run traces (`tools/lua/trace.lua`), unless marked otherwise.
The debug tool built on this: `tools/debug/` (see the end).

## Scene machine

- The main loop F_80012898 calls `table 0x80064270[scene](task)` every frame: 53 scenes, 0x00-0x34. Most handlers call
  their own `table[step]`; `tools/scenes.py` prints every scene's steps, pages and word lists.
- Two tasks. Scene u16 at 0x80136B34 (task 0) and 0x80136B36 (task 1, normally 0x10 = idle). Step u16 at 0x80136A44 / 46.
  0x80136A3C = wait counter shared by the steps.
- F_800142AC(task, scene, step, return scene, return step) goes to a scene and pushes where to go after it;
  F_80014334(task) pops. Stack count u16 at 0x801367B8 + 2 x task, scenes at 0x8014B810 + 8 x task, steps at 0x801CBF40 +
  8 x task. Every change goes through scene 0x0B, the fade, so replacing the stack entry during a fade enters any scene.
- 0x80136A40 (table 0x80064354) and 0x80136A28 are draw modes, not the scene number.

| Scene | What |
|---|---|
| 00 | the match (01, 02, 05-0A, 08, 11-16, 19 are parts of it) |
| 03, 04 | match lost "GAME OVER" -> 30; won "STAGE CLEAR", stage + 1 |
| 0B | fade, then return |
| 0C | options; the leftover sound test F_80031B5C runs there |
| 0D, 0E | match setup and start |
| 0F | all badges collected (texts at steps 5 and 15) -> 28 or 29 |
| 17, 18 | a versus round won -> 0E or 27: 17 against player 2, 18 against the computer. The task that enters it is the winner, so both show player 1's win on task 0 (read in F_800185E0, which first clears all tasks, the match clock among them; seen in a playtest) |
| 1A | talk before a match (box; step 4 = Hanako's extra call) |
| 1B | credits: odd step 2n-1 draws page n |
| 1C, 1D, 22 | boot; opening crawl; its second part |
| 1E | title and main menu |
| 1F, 21 | how-to-play menu; the demos, also shown when the title idles |
| 20, 23 | versus character, level, ready; the VS card |
| 24, 26 | story character select; the story's introduction |
| 25 | words after a win -> 2B |
| 27 | "TRY AGAIN?" after versus |
| 28, 29, 2A | the photo a year later; the school spirits' wish; the epilogue |
| 2B, 2C, 2D | save; load; memory card messages |
| 2E, 31, 32 | profiles of Kazumi, Haruto, Mutsuki (three pages each) |
| 2F | card check before versus -> 20 |
| 30, 33 | save prompt after a game over; last save with the "you can now pick me" message -> 0F |

## Variables

| Address | What |
|---|---|
| 0x80136940 / 41 | lead (0 Haruto, 1 Mutsuki, 2 Kazumi) = player 1's character / rival |
| 0x801367D8 | stage 0-32, three for each opponent; 33 = story cleared |
| 0x801367DC | difficulty 0 easy, 1 normal, 2 hard |
| 0x80136A04 | mode: 2 story, 0x12 beginner, 1 versus computer, 0 versus player 2, 8 demo |
| 0x80136AC8, 0x801367E6 | number of players; player 2 is the computer |
| 0x80136AD4 / D5 | versus rounds won |
| 0x80136A24 | which how-to demo (0-5 = A-F, 6 = all of them) |
| 0x80136AF0 | new button presses |

Opponents by stage / 3: Nino-kun, Kagamiko, Giant-kun, Hanako-san, Red Mantle, Blue Hanten, the other two leads, Treasury
Committee, Yamiko, the Chairman. **Easy goes from stage 24 to 30 (no Treasury Committee, no Yamiko), normal from 27 to 30,
and the ending differs too:** easy -> 28 -> credits; normal -> 29 -> credits; hard -> 29 -> 2A -> credits.

## Dialogue = {page, typing script}

F_80042748(task, page, script) draws a page (`text.md`) and starts typing; F_80023768 runs the script, whose next byte is
at 0x80136A10. A box holds three lines.

| Byte | Meaning |
|---|---|
| 00-10 | type that many cells of the current line |
| FE | next line |
| FD | wait for the voice to end, then draw the arrow |
| FC | wait for circle or triangle, then clear the box |
| F9 g c | play voice group g, channel c |
| FA n / FB n | call function n (0x800654B4) / draw page n (0x800654E4: 800654BC, DC, C4, CC, D4) and restart at its line 0 |
| F8, F7 | set a 30-frame timer / count it down, then clear the box |
| FF | end |

132 pages have a script, 135 scripts in all: 90 pages from the tables below, the rest from addresses in code (how-to demos,
Hanako's call, wish 1 and 2; `tools/textmap.py`, page_scripts). Four more pages are drawn by FB. **For phase 5: English lines have other lengths, so every script's cell counts must be rewritten.
F9 pairs each voice clip with its text** (`voice` in `script/`).

Tables of pairs: talk before a match 0x80078AB8 + (opponent x 3 + lead) x 8 (11 opponents); introduction 0x80078CA8 + lead x
8; after a win 0x8007A46C + lead x 0x50 + n x 8 (n = 0-9, no Chairman); all badges 0x8007A768, light 0x8007A7C0, photo
0x8007A8D8, wish 3 and 4 0x8007AA9C and 0x8007AB2C, epilogue 0x8007ACE0, 0x8007AD2C and 0x8007AE94, each + lead x 8.
Fixed: Hanako's call, page 0x80078D2C (script 0x80078D38, Mutsuki's 0x80078D40); wish 1 and 2, pages 0x8007A994, 0x8007A9C4.

## Memory card

File BISLPS-00668, block 1. Three equal copies at +0x200, +0x280, +0x300, 128 bytes each: three slots of 6 bytes {lead (FF =
empty), stage, cleared (1 easy + 2 normal + 4 hard), 1, difficulty, 2}, zeros, and the XOR of the first 127 bytes. In RAM at
0x8014B7BC. F_800137E8 returns the card's state (0 ok, 1 none, 3 unformatted), F_80013DDC non-zero when it is full.

## The debug tool (`tools/debug/`)

| File | Use |
|---|---|
| `warp.lua`, `scenes.lua` | 205 scenes by name from a cold boot (command in AGENTS.md). scenes.lua defines them; `mktsv.py` writes `scenes.tsv` from it |
| `check_debug.py` | the phase check: all scenes, edited saves, viewer. `--only REGEX` reruns some scenes. States and shots: `work/states/scenes/` |
| `viewer.py` | any page or word by id in the game's own box; `--all` |
| `save.py` | edit the card's three slots |
| `result.lua` | in a running match L2 wins, R2 loses, through the scenes a real result enters (for playtests) |
| `textproof.py` | which pages can be read in a shot of the original disc (glyph match, no OCR) |
| `explore.py` | try SCENE:STEP:LEAD:STAGE combinations side by side |

- Some scenes show missing letters or a black screen unless entered through the one that loads their graphics: 1F through 1E
  (menu presses), 26 through 24, 2D through 2B, 28-2A through 0F, credits page n through 1B:0.
- The emulator has no pad in port 2: versus scenes let the computer play it.
- Not covered by a warp: practice mode with two characters and the full-auto demo (same texts as the matches and demos A-F).
- `viewer.py` and `textproof.py` read the original EXE and .KNJ files. When phase 5 changes the page format, give the
  viewer the new line lengths; `--no-check` already skips the glyph comparison.
