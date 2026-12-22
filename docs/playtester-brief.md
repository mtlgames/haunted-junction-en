# Playtester brief - Haunted Junction: Seitokai Badge o Oe! (PS1)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own (SESSION), a start state and a goal.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for names and terms. Read long files in parts (offset/limit).
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
Run from the repo root. `PLAY` = `python -X utf8 ~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/scripts/play.py`
```
PLAY SESSION --rom ROM --bios tools/bios/scph5500.bin --script tools/debug/result.lua --state STATE --wait 60   # once
PLAY SESSION circle                                      # press circle, wait 60 frames
PLAY SESSION circle circle circle --gap 450 --every 150  # dialogue: several boxes, on sheets
PLAY SESSION "l2*10" --wait 1200 --every 150             # win the running match (cheat, below)
PLAY SESSION --back 2                                    # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path, or sheets too with `--every`. Read them, then decide the next press. Never read a PNG in the
same batch of tool calls as the command that makes it. Other emulators share this machine, so a call can wait up to a
minute for its turn: do more in one call rather than many small ones, never start two at once, and give each call
`timeout` 300000.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try cross, start, then `--back` and take another path.
  Note it in the report if a real player would get stuck too.

## This game
- A puzzle game with a story. Balls fly in from the edges; the lead in the middle turns to catch them, and equal colours
  clear. Circle confirms in menus, cross goes back, START skips or pauses.
- Main menu: Beginner Mode, 1P Mode (the story), 2P Mode, Options.
- Story: pick a lead (Haruto, Mutsuki, Kazumi), a level (easy, normal, hard), an introduction, then for each opponent
  a talk, three matches, and words after the third win, sometimes with a Badge message. Save prompts come between.
- Dialogue: a box types its text and waits for the voice clip; the blue flame at the lower right shows that it waits for
  circle. A press before the flame does nothing. Boxes with long clips take over 400 frames, so use `--gap 450
  --every 150`, 3 to 5 boxes a call; read every box on the sheets. Some scenes (opening, demos, credits) run by
  themselves.
- **Cheat (on in your session): L2 wins the running match at once, R2 loses it.** Hold it 10 frames, `"l2*10"`, once
  the count-down is over and the balls come in; it does nothing anywhere else. The next match of the same opponent starts by itself
  about 1100 frames later, so `"l2*10" "l2*10" "l2*10" --gap 1200 --every 200` clears an opponent from its first match,
  and the last frames show what follows. The score stays low: not a bug.
- In 2P mode against the computer both L2 and R2 may end the round as player 1's win.
- In a story, NO at a save prompt is `down circle`. The credits take about 5,500 frames; THE END waits for circle. The title
  goes to a demo after about 700 idle frames.
- Helper scripts go into your SESSION folder, not a shared one: testers running side by side overwrote each other's.
- The game keeps English of its own (STAGE CLEAR, READY, STOCK, COUNT, NEXT, TRY AGAIN?), and the word 聖 stays as an
  emblem on the title logo and the badge message. Neither is a bug. Voices are Japanese.
- The pad in port 2 is not connected; two-player modes against the computer work.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the
  option does (check by choosing it), an answer that doesn't match what was said before it.
- The story: does each scene make sense after the last one? Does anyone know something they can't know yet?
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading). No issues: say so.
### Notes
Controls and screens learned, for the next playtester.
