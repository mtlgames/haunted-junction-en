# Script format

`script/*.json`, written from the disc by `tools/extract.py`. Edit `en` and `notes` only; everything else is regenerated
by `--force`, which keeps those two. `--check` re-encodes the Japanese side and compares it with the disc.

## Text to translate

| File | Holds |
|---|---|
| `01_opening` `02_intro` `03_talk` `04_win` `05_ending` | the story, in playing order; in 02-05 each lead (Haruto, Mutsuki, Kazumi) has their own version |
| `06_howto` `07_profiles` `08_credits` | how-to demos A-F, character profiles, credits |
| `09_unused` | one page the game never shows |
| `10_menu` | words (`w…`), loose letters on a screen (`s…`), the memory card title |

Fields of a dialogue entry (one page):

| Field | Meaning |
|---|---|
| `id` | address of the page in the EXE; the string viewer takes it |
| `scene`, `speaker`, `hint` | context for the translator |
| `jp` | the lines as the screen shows them, joined by `\n`; an empty line is a gap on the page |
| `en`, `notes` | ours |
| `boxes` | lines in each text box (3 at most); absent where the page is not typed into the box |
| `voice` | clips as group-channel, one for each box; more than one string: one for each typing script (lead) |
| `scripts` | typing scripts: address -> bytes (`docs/re/scenes.md`) |
| `records` | the page's records (`docs/re/text.md`) |
| `under` | the characters that ♥ and 遥 are stamped over |
| `refs` | addresses that point to the page |

Menu words have `address`, `where` (screens and positions) and `sheet` (which font texture draws them); `ids` only where
the letters alone do not give the sprite ids.

## Data for the build

- `lists.json`: every sprite list with words, records as `what x y slot depth attr`; `w010` is word 10, a number is one sprite.
- `knj.json`: each .KNJ file's number, size in cells, address of its EXE copy, and the lines no page shows.
