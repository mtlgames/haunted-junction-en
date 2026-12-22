# Script format

`script/*.json`, written from the disc by `tools/extract.py`. Edit `en` and `notes` only; everything else is regenerated
by `--force`, which keeps those two. `--check` re-encodes the Japanese side and compares it with the disc.

## Text to translate

| File | Holds |
|---|---|
| `01_opening` `02_intro` `03_talk` `04_win` `05_ending` | the story, in playing order; in 02-05 each lead (Haruto, Mutsuki, Kazumi) has their own version |
| `06_howto` `07_profiles` `08_credits` | how-to demos A-F, character profiles, credits |
| `09_unused` | one page the game never shows |
| `10_menu` | the original's words (`w…`) and loose letters (`s…`), for reference; only the memory card title is translated here |
| `11_screens` | menus and system messages, one entry for each line as it reads on screen |

## Writing the English

Width is counted in pixels; the build wraps lines itself and stops with the entry's id when something does not fit.
`python -X utf8 tools/boxes_check.py` checks all of it without building. Any printable ASCII, plus é × – — ★ ♥ ♪, curly quotes and ….

- **Typed dialogue** (entries with `boxes`): boxes are separated by an empty line. Write at least as many boxes as
  `boxes` has numbers: each has its own voice clip, so keep the content box by box. A box shows 3 lines of `max` pixels
  (224: about 36 letters); longer text goes on in another box by itself. More boxes at the end are fine. A page holds
  16 lines in all. Force a line break with `\n`.
- **`|` in a box** (Hanako's call, `80078D2C`): what follows is typed only by the script that types the whole box.
- **Pages shown whole** (no `boxes`: opening, profiles, credits): `lines` lines of `max` pixels. Keep empty lines where the
  original has them; in the credits a logo stands in some of those gaps.
- **Menus**: one line of `max` pixels. `place` says how it is aligned; the build centres by itself. `letters` (`w103`): four
  capitals at most. `original`: English on the original disc already, its own letters stay, so `en` has to say the same.

Fields of a dialogue entry (one page):

| Field | Meaning |
|---|---|
| `id` | address of the page in the EXE; the string viewer takes it |
| `scene`, `speaker`, `hint` | context for the translator |
| `jp` | the lines as the screen shows them, joined by `\n`; an empty line is a gap on the page |
| `en`, `notes` | ours |
| `boxes` | lines in each text box (3 at most); absent where the page is not typed into the box |
| `voice` | clips as group-channel, one for each box; more than one string: one for each typing script (lead) |
| `max`, `lines` | pixels in a line; lines in a box, or on a page shown whole (measured: `docs/boxes.tsv`) |
| `scripts` | typing scripts: address -> bytes (`docs/re/scenes.md`) |
| `records` | the page's records (`docs/re/text.md`) |
| `under` | the characters that ♥ and 遥 are stamped over |
| `refs` | addresses that point to the page |

Entries of `11_screens` are `LIST:record` (a line of a sprite list) or a word drawn by code; `x`, `y`, `cells` (sprites it
may use) and `bold` are for the build.

Menu words have `address`, `where` (screens and positions) and `sheet` (which font texture draws them); `ids` only where
the letters alone do not give the sprite ids.

## Data for the build

- `lists.json`: every sprite list with words, records as `what x y slot depth attr`; `w010` is word 10, a number is one sprite.
- `knj.json`: each .KNJ file's number, size in cells, address of its EXE copy, and the lines no page shows.
