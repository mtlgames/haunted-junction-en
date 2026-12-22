# Bugs

Every line of a playtest report, ticked once it is fixed and seen on the new disc, or ruled no fault of the patch, with the
reason. `tools/release.py` stops while one is open.

## 2026-12-22 agent playtest - haunted_en.bin sha1 d71756b20d08

Four testers (`docs/playtester-brief.md`) on the release candidate, matches won with `tools/debug/result.lua`. Played to the end,
with every dialogue box, the credits and the title after them: Haruto on easy (27 stages), Mutsuki on normal (30), Kazumi on
hard (33). The fourth played options, demos, beginner mode (its first stage by hand), 2P mode against the computer, and
saving, overwriting and loading. No Japanese left, no text cut off, no wrong name, no freeze of the game's own.
Evidence, on this machine only: `work/play/p1` to `p4`. "Fixed" = on the disc with sha1 96a13237f647.

- [x] p2 step 0020, p3 step 0025 - blocker - STAGE CLEAR - the time bonus counts past 0 and never ends. The cheat's fault, not
  the disc's: a real win stops the match clock first (F_800185E0 clears all tasks), the cheat left it running, and the bonus
  ends only at exactly 0. The cheat stops it now. The same match won at 16 moments: old cheat stuck at 10, new one at none.
- [x] p1 step 0026, p2 step 0048, p3 step 0023 - wording - badge message - "BADGE GUARDED!" beside six Badges. Fixed: "Badge
  Guard!" (A17 in `docs/decisions.md`).
- [x] p1 step 0011 - wording - badge message - the 's of "Nino-kun's", purple on the blue curtain, is easily missed. Fixed:
  yellow like the name.
- [x] p1 step 0035, p3 step 0038 - wording - credits - "Original work", the only heading not in title case. Fixed.
- [x] p4 step 0041 - wording - 2P mode, screen layout - "Vertical / Horizontal" do not say that they split the screen. Fixed:
  "Left/Right", "Top/Bottom" (A18).
- [x] p4 step 0014-0015 - wording - how-to demo B - the force field is named and never tied to what it does. Fixed (A19).
- [x] p4 step 0069 - wording - saving over a used file - "Erase the old data?" reads like deleting. Fixed: "Overwrite the old
  data?".
- [x] p4 step 0025 - wording - how-to demo C - no text says which button calls an item. Kept: neither does the original, and
  the button depends on the controller type.

Seen by the testers and the game's own behaviour, the same code as on the original disc: NO at "Load this file?" starts a new
game; an empty file cannot be loaded and nothing says so; cross does not go back in the save prompts; "Save to this file?"
stays above "Saved.".

Not played: a story lost and won without the cheat all the way, demos D and E to their end (the tour shows every box of
them), two players with two pads.
