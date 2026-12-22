# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/ark12.txt` | Ark Pixel, 12 px proportional, latin: https://github.com/TakWolf/ark-pixel-font release 2026.11.10 | OFL 1.1 (`fonts/ark-pixel-OFL.txt`) | yes, as rendered glyphs; keep the licence text in the release | all English text: dialogue and menus | 102 glyphs baked to text by `tools/bake_font.py`; `tools/font.py` adds the outline, the menus' two-colour fill and a bold with 2 px strokes |
| `fonts/TitanOne-Regular.ttf` | Titan One: https://github.com/google/fonts/tree/main/ofl/titanone (2026-12-22) | OFL 1.1 (`fonts/TitanOne-OFL.txt`), Reserved Font Name "Titan" | yes, as drawn pictures | "Junction" of the title logo, "GAO!" of the magazine logo | drawn, coloured and outlined by `tools/gfx.py` |
| `fonts/Anton-Regular.ttf` | Anton: https://github.com/google/fonts/tree/main/ofl/anton (2026-12-22) | OFL 1.1 (`fonts/Anton-OFL.txt`) | yes, as drawn pictures | subtitle banner of the title screen | same |
| `fonts/Bangers-Regular.ttf` | Bangers: https://github.com/google/fonts/tree/main/ofl/bangers (2026-12-22) | OFL 1.1 (`fonts/Bangers-OFL.txt`) | yes, as drawn pictures | "Badge", "Won!", "Guarded!" | same |
| `fonts/LilitaOne-Regular.ttf` | Lilita One: https://github.com/google/fonts/tree/main/ofl/lilitaone (2026-12-22) | OFL 1.1 (`fonts/LilitaOne-OFL.txt`) | yes, as drawn pictures | the owners' names in the badge message, the combo labels | same |

The build reads `gfx/*.png`; only `tools/gfx.py make` needs the .ttf files. The portrait names, the copyright line and
"Monthly Dengeki Comic" are drawn in `fonts/ark12.txt`.

The original's own letters (menu font in the EXE, TEX2/KANA.TEX) are not in the repo; "LEFT" under CONTINUE and the words
the original already shows in English are drawn with them from the player's own disc.
