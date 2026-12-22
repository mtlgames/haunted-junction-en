# Haunted Junction: Seitokai Badge o Oe! (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/SKILL.md`; the skill directory is what `python tools/skill.py` prints). Read it before ROM, text or QA work. One-time after cloning: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/haunted_en.bin + .cue (checks the dump against `rom.sha1` first; edits go in its `EDITS` list; `--identity`: byte-identical repack; `--marker`: every box filled to its limit, with ids -> build/marker.bin; `--qa ID=TEXT`: one text replaced -> build/qa.bin)
- Marker:   `python -X utf8 tools/marker_check.py` (phase-5 check, 7 min: every text whole in every scene, pictures undamaged, all glyphs). Width gate alone: `tools/boxes_check.py` (measured in `docs/boxes.tsv`). Any English build: `tools/debug/drawn.py`, `walk.py`, `same_art.py`
- Check:    `python -X utf8 tools/check.py`  (phase-7 check, 13 s: tests + lint, run in parallel, slow test files in `PARTS`; the pre-commit hook runs this; must also pass on a fresh clone). Its disc part alone, with every problem listed: `tools/insert_check.py` (builds, unpacks, reads every text and picture back; a new kind of write to the EXE needs a line in its `permitted()`)
- QA:       `python -X utf8 tools/qa_check.py` (phase-8 check). After any change to the disc: `tools/tour.py` (every scene and route as sheets, 10-40 min by how busy the shared emulator slots are; only cases not done on this build), `qa_gate.py init work/qa/manifest.tsv work/qa/tour --glob "*.png" --build build/haunted_en.bin`, `qa_gate.py todo`, then the skill's `vqa.py` with `docs/visual-qa-brief.md --jp work/qa/tour_jp`; an unchanged sheet keeps its verdict
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/haunted_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on the title screen; original disc: `rom/Haunted Junction - Seitokai Badge o Oe! (Japan).cue`)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/haunted_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='name'" --frames 6500 --sheet` (ends by itself at the scene, `--var STAY=1` plays on; 205 scenes: `tools/debug/scenes.tsv`, how they work: `docs/re/scenes.md`; never ask the user to play to a scene)
- Viewer:   `python -X utf8 tools/debug/viewer.py 8007A20C w115` (any dialogue page or menu word in the game's own box -> `work/qa/viewer/`; `--all`; `--rom build/haunted_en.cue`)
- Debug:    `python -X utf8 tools/debug/check_debug.py` (phase-2 check, 2 min: every scene, edited saves, viewer; `--only REGEX` reruns some scenes). Edit a memory card: `tools/debug/save.py`
- Playtest: agent type `playtester` with `docs/playtester-brief.md`, on a copy of the disc in `work/play/rc/` (an open disc blocks the build); `tools/debug/result.lua` lets it win (L2) or lose (R2) a match. Reports end up in `docs/bugs.md` (`play.py --export`), each line fixed or ruled
- Release:  `python -X utf8 tools/release.py --version X.Y [--force]` (phase-9 check: build, all checks side by side, xdelta patch applied again and searched for original data, zip in `release/`; its README is `docs/release_readme.txt`; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Setup:    `python -X utf8 tools/doctor_check.py` (phase-0 check)
- Extract:  `python -X utf8 tools/extract.py --check`  (phase-4 check: `script/` gives the original bytes back; without `--check` it writes missing files, `--force` rewrites all but keeps the English)
- Text:     `python -X utf8 tools/batches.py lint | fix FILE | pairs | chapters` (change English only through `fix`, rows `id<TAB>English` with `\n` for line breaks; then `chapters` and a new story review of what changed: `docs/story-reviewer-brief.md`, verdicts in `work/qa/story/`)
- Graphics: `python -X utf8 tools/gfx.py make [NAME..] | view | check` (drawn texts -> `gfx/*.png`, inserted by the build). Phase-6 check of script, story pass and graphics: `tools/translate_check.py`
- Recon:    `python -X utf8 tools/recon_check.py` (phase-1 check). Read the script: `tools/pages.py` (dialogue by page), `tools/spawn.py` (menus); all recon tools are listed in `docs/re/README.md`

## Paths
- Original disc: `rom/Haunted Junction - Seitokai Badge o Oe! (Japan).cue` + `.bin` (one MODE2/2352 track; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked copy: `work/disc/tree/` + `work/disc/layout.xml` (made by `disc.pristine()` in `tools/disc.py` when missing).
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (release `qa-2`, https://github.com/mtlgames/pcsx-redux/releases/download/qa-2/pcsx-redux-qa-70bd9f85-win64.zip; gitignored), BIOS `tools/bios/scph5500.bin`. Disc tools: `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0). Refetch any with the skill's `fetch_emu.py`; versions in `tools/*/SOURCE.txt`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/*.json`, format in `docs/script-format.md`; edit only `en` and `notes`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- Independent reviews: `review_agent.py` / `vqa.py` with `claude:claude-opus-5-6:high` (D7).
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Slow commands: split independent parts and run them side by side (`tools/check.py`, the skill's `pool.py`; `emu.py` caps itself at half the cores); never drop a check to save time.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
