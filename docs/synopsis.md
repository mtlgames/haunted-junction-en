# Synopsis

Everything here comes from the game's own script. `scripts:` and `lead:` lines tell `tools/batches.py chapters` which
lines make up a chapter of the story pass.

Saito High is haunted. The Holy Student Council, three students from religious families, looks after the school
spirits: Haruto Hojo (church; the President, wants to leave the Council), Mutsuki Asahina (shrine; the Vice President)
and Kazumi Ryudo (temple; a medium whom spirits take over). Through Kazumi's body the first student council president
tells them of seven Badges: collect all, and "every wish" comes true. Each lead sets out alone, beats the spirits who
hold a Badge, and in the end the other two leads as well, who have the same idea.

Order of opponents: Nino-kun, Kagamiko, Giant-kun, Hanako-san, Red Mantle, Blue Hanten Nee-san (who calls Red Mantle her
big brother and wants revenge), the two other leads, the Treasury Committee, Yamiko, the Chairman. Easy leaves out the
Committee and Yamiko, normal leaves out Yamiko.

**Late reveal:** the Chairman is the first Holy Student Council President and himself a school spirit, and "every wish"
means the wish of all the school spirits, not the winner's. Nothing before the ending may give this away; the opening's
"any wish" has to work both ways.

Endings: on easy the leads look at a photo a year later; on normal and hard the Chairman takes the wish and then
consoles the lead (epilogue).

- Yamiko hates every Hanako and is in love with Kazumi, whom she takes for a "Taro-san".
- Kazumi adores Hanako-san and wants a photo book of all Hanako-sans of Japan.
- Mutsuki orders Nino-kun about; he wants to be free of her. She likes pretty boys and wants a resort in Nasu.
- Haruto and the Chairman have an old quarrel: his letter of resignation is never accepted.

## Opening
scripts: 01_opening.json

## Haruto's story
scripts: 02_intro.json 03_talk.json 05_ending.json 04_win.json
lead: Haruto

## Mutsuki's story
scripts: 02_intro.json 03_talk.json 05_ending.json 04_win.json
lead: Mutsuki

## Kazumi's story
scripts: 02_intro.json 03_talk.json 05_ending.json 04_win.json
lead: Kazumi

## How-to demos
The spirits explain the rules, demo by demo (A-F). These boxes go on by themselves, so they have to be quick to read.
scripts: 06_howto.json

## Profiles, credits, menus
Not a story: read for one voice, one spelling and natural menu English. 800654BC is never shown in the game.
scripts: 07_profiles.json 08_credits.json 09_unused.json 10_menu.json 11_screens.json
