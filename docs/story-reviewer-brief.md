# Story reviewer brief - Haunted Junction: Seitokai Badge o Oe! (PS1)

You read one chapter of a Japanese -> English fan translation of a 1997 comedy puzzle game straight through, in story
order, the way a player meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.
A lead's story holds what that lead sees; the endings in it are alternatives (easy, or normal and hard). `\n` is a line
break and `\n\n` starts the next text box. Every box has its own voice clip and holds 3 lines of about 36 letters, so a
suggestion must keep the boxes and be no longer than about 100 letters for each.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | scene | JP` / `EN`. Read ALL of it before
  judging, in passes (Read with offset/limit) if over ~4 KB, until you reach its last line, `## END - N entries`.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character),
  `glossary.md` (rulings at the top).

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`. A level with no issue holds exactly the line `None.` and nothing else;
remarks on what is fine go after the assessment (a script reads these sections, and counts any other line as an issue).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
