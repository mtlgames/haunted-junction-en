# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/ark12.txt` | Ark Pixel, 12 px proportional, latin: https://github.com/TakWolf/ark-pixel-font release 2026.11.10 | OFL 1.1 (`fonts/ark-pixel-OFL.txt`) | yes, as rendered glyphs; keep the licence text in the release | all English text: dialogue and menus | 102 glyphs baked to text by `tools/bake_font.py`; `tools/font.py` adds the outline, the menus' two-colour fill and a bold with 2 px strokes |

The original's own letters (menu font in the EXE, TEX2/KANA.TEX) are not in the repo; "LEFT" under CONTINUE and the words
the original already shows in English are drawn with them from the player's own disc.
