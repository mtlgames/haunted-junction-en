# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 are the owner's standing answers, given in the unattended run's prompt.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-22 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). |
| D2 | 2026-12-22 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-22 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-22 | Abbreviations | engine work first (default), abbreviate | The skill's default: full names and terms, engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-22 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-22 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through every checkpoint. |
| D7 | 2026-12-22 | Review agent for independent reviews | any `agent:model:effort` | `claude:claude-opus-5-6:high` since phase 6 (the harness's setting; it wins over this file); before that `antigravity:gemini-4-neon-high`. |
| D8 | 2026-12-22 | Publishing | release, zip only | Stop at a built and verified release zip: never run `gh release create`, never change the repo's visibility. Replaced by D9. |
| D9 | 2026-12-24 | Publishing v1.0 | publish, wait | The owner opened the human QA session, filed no reports, and asked to publish: repo public, release v1.0. Later releases still need the owner's word. |

Made by the agent under D6 (pre-approved); the user can still change them.

| # | Date | Question | Options | Decision and reason |
|---|---|---|---|---|
| A1 | 2026-12-22 | Font | the game's 16 px letters; a pixel font drawn proportionally | Ark Pixel 12 px, proportional, for dialogue and menus: about 36 letters fit where the original has 14, so no text needs abbreviating. OFL, so it may ship. |
| A2 | 2026-12-22 | Dialogue text over portraits | plain white as in the original; outline | Dark outline: thin white letters were hard to read on hair and white walls. |
| A3 | 2026-12-22 | Menus | one sprite for each letter with a width table; whole phrases as pictures | Phrases as pictures in the letter sheet: fewer sprites than the Japanese, any width, no new drawing code. |
| A4 | 2026-12-22 | How long a finished box of the how-to demos stays | 30 frames as in the original; longer | 90 frames: these boxes go on without a button, and English takes longer to read. |
| A5 | 2026-12-22 | あと n 回 under CONTINUE | "n LEFT"; "LEFT n" | "n LEFT", with the menu font's capitals, the only letters loaded there. |
| A6 | 2026-12-22 | Mutsuki's taste for young boys (美少年, ショタコン, チェリー・ボーイ) | literal, with the slang; plain "pretty boys" | Plain and harmless: "pretty boys", "cute little boys", "Pretty Boy Palace in Nasu". The running joke stays; words with a sexual second meaning do not, nor the age limit she names (`8007A328`: "grown men" for 12 and over). |
| A7 | 2026-12-22 | Hanako-san's name on the 64 px portrait of the versus select | "Hanako-san" cut by the cursor's frame; "Hanako" | "Hanako": 5 px too wide otherwise. It is her name, not an abbreviation; everywhere else she is Hanako-san. |
| A8 | 2026-12-22 | A lone short word on the last line | reword about 25 texts; even out the lines | The build evens out the lines of such a paragraph (`font.wrap`). |
| A9 | 2026-12-22 | Names on the story character select (surname over given name) | keep the order; swap | Swapped: given name on top (D1). |
| A10 | 2026-12-22 | How the drawn texts are worded and styled | keep the ghost logo look; plain lettering | Same look as the original in open fonts: "Junction" keeps the ghost and the wisps, the reading plate over HAUNTED is gone, the badge message reads "Nino-kun's / Badge / Won!". The two 聖 emblems stay. |
| A11 | 2026-12-22 | "NEXT (PUSH START)", "EXIT (PUSH START)", English on the original disc already | redraw in our font; keep the original letters | Kept (`place` = `original`): in our narrow font they looked out of place under the wide "1PLAYER CONTROL". |
| A12 | 2026-12-22 | "Red Mantle" on the 64 px portrait of the versus select | "Mantle"; a 6 px space (too wide); a 3 px space | 3 px space: the full name is readable and stays clear of the cursor's frame. |
| A13 | 2026-12-22 | Headings of the versus selects, whose final period was lost on the portraits | shorter text; 5 px higher | 5 px higher (`menus.RAISED`). |
| A14 | 2026-12-22 | "Hanako" on the match portrait: the yellow ring crosses the H | move the name; leave it | Left: the ring crosses the original 花 in the same place, and the name is as wide as the free part of the portrait. |
| A15 | 2026-12-22 | The badges' power (望みがかなう) | any wish; every wish | "every wish" for every speaker, because the ending quotes it; only the how-to demo says "any wish at all will come true". |
| A16 | 2026-12-22 | "Tomoko Kojima" in the credits, whose last letter ran under Nino-kun's portrait | two lines; move the text | The page starts 16 px further left, and so does the Chairman's, for the same layout. |
| A17 | 2026-12-22 | "Badge ... Guarded!" beside six Badges (three playtesters stumbled over it) | "Badges" as a second picture; "Guard!" | "Badge Guard!", as in the Japanese: right for any number, with the picture it shares with "Badge Won!". The 's of the owner's name is yellow like the name, no longer purple on blue. |
| A18 | 2026-12-22 | タテモード / ヨコモード, how the screen is split for two players | "Vertical" / "Horizontal"; "... Split" (too wide for the line's five cells) | "Left/Right" and "Top/Bottom": they say what the player gets. |
| A19 | 2026-12-22 | How-to demo B names the force field (力場) once and never says what it does; so does the Japanese | leave; say it | "the force field pulls it toward the cross-shaped lines": the demo is there to explain this. |