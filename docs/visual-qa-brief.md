# Visual-QA reviewer brief - Haunted Junction: Seitokai Badge o Oe! (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents. Sheets come from `tools/tour.py`; the original
disc's sheets with the same ids are in `work/qa/tour_jp/`. How to run the reviews: the skill's `scripts/vqa.py`.

## Judge
The game: a ball puzzle with dialogue between the matches. A sheet is one column of shots of one or more scenes, twice
the real size. Dialogue sheets show only the text box part of the screen, one shot for each box, in order; the others
show whole screens. When two halves are side by side, the left one is the English build and the right one the original.

An `issue` is any of:
- Japanese still visible in the English half (the two emblems with the character 聖 on a badge stay on purpose);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: a heading, an option in its selection box, a label;
- garbage tiles, wrong or missing glyphs, a missing piece of a letter, stray pixels across letters;
- broken line breaks: a word split mid-line, a one-word last line;
- an empty box where text belongs;
- a cursor, icon or other text covering a letter; two choices joined on one line; text left over from the previous
  screen; a credits or list line cut at a page edge; Japanese pixels left beside English;
- text that can't be read against its background (try hard before you say so: it is white with a dark outline);
- a spelling or grammar mistake, or a name that differs from the glossary.

A defect that repeats across shots or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or
"nit" is never a reason for `ok`.

Standing non-bugs, `ok`:
- text still typing out or scrolling, a screen mid-fade, a cursor caught mid-blink, a blank or black shot;
- the English and the original half showing a different moment, or a different number of boxes: English pages are broken
  into boxes of their own, so box 3 on the left need not be box 3 on the right; compare the scenes, not the rows;
- dialogue drawn over the portrait and the background with no box: the original does the same;
- anything identical in the original's half, such as text that a portrait or a sprite passes over in both;
- in the menus, the heading in blue with a white outline and the cursor star left of the chosen line;
- one unusual hyphen or line in a short last line: only a last line of a single short word counts as broken;
- `sprite_*`: labels put on the screen by a debug tool, at places the game does not use. Judge only the labels;
- "Magazine Serialization" under the magazine's logo, "n LEFT" under CONTINUE, "Hanako" (no "-san") on the small portrait
  of the versus select, and given names above surnames on the story select are rulings of this project.

## Verdicts
One line for each id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which shot counted from the top, which text,
what is wrong).
