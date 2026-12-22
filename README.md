# Haunted Junction: Seitokai Badge o Oe! English translation

Unofficial English fan translation of **Haunted Junction: Seitokai Badge o Oe!** (PlayStation, MediaWorks, 1997), a puzzle game
with a story from the school comedy *Haunted Junction*: the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story and dialogue, all three leads and all levels | Translated |
| How-to-play demos, character profiles | Translated |
| Menus, options, save and memory card messages | Translated |
| Title screen, logos, badge messages, combo labels | Redrawn in English; the emblem 聖 stays |
| Credits | Translated |
| Voices | Japanese; the dialogue boxes carry their text |

Known issues:
- Short voice clips outside the dialogue boxes, such as calls during a match, have no subtitles.
- The readings of eight staff names in the credits are best guesses (`glossary.md`, Credits).

The patch is for this disc (Haunted Junction - Seitokai Badge o Oe! (Japan), SLPS-00668, one track, MODE2/2352):

| | |
|---|---|
| Size | 206,218,656 bytes |
| CRC32 | `273DAA38` |
| MD5 | `9e3ea685378fd585f110b8f44345ed47` |
| SHA-1 | `18b3f1a41ccbee199234e3d9d4a0aa5bb98a22c2` |

Tested in PCSX-Redux with a Japanese BIOS, not on a real console. Start from the beginning, not from a savestate made
with the Japanese disc or an older patch; memory card saves of the Japanese version keep working.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs:

- Python 3.12+ with `numpy` and `pillow` (`pip install numpy pillow`)
- your own dump of the Japanese game
- a Japanese PS1 BIOS, `scph5500.bin`, in `tools/bios/` (the tools read the Japanese text by comparing it with the BIOS font)
- [mkpsxiso 2.30](https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30), unpacked in `tools/mkpsxiso/`
- [armips 0.11.0](https://github.com/Kingcom/armips/releases/tag/v0.11.0), unpacked in `tools/armips/`

```sh
git clone https://github.com/mtlgames/haunted-junction-en
cd haunted-junction-en
# copy your dump to: rom/Haunted Junction - Seitokai Badge o Oe! (Japan).bin (and its .cue)
#   (206218656 bytes, SHA-1 18b3f1a41ccbee199234e3d9d4a0aa5bb98a22c2; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/haunted_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint; says so when it could not read the disc
python -X utf8 tools/release.py --version X.Y          # checks everything, then the patch and its zip in release/
```

The release script also needs [xdelta3 3.1.0](https://github.com/jmacd/xdelta-gpl/releases/tag/v3.1.0) in `tools/xdelta3/`,
the translate-retro-game skill, and the QA records of `tools/tour.py`, which are not in the repo.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is MediaWorks's and is included only so
the translation can be checked against it. Haunted Junction is (c) its rights holders; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
