Haunted Junction: Seitokai Badge o Oe! (PlayStation)
English translation patch v{VERSION}
===========================================================

Unofficial fan translation of "Haunted Junction 聖徒会バッジを追え!", a puzzle game with a story,
SLPS-00668, MediaWorks, 1997. This zip holds only a patch and this file. No game data is included,
and pre-patched discs are not distributed: you need your own dump of the Japanese disc.

The disc it applies to
  Haunted Junction - Seitokai Badge o Oe! (Japan).bin  (one track, MODE2/2352)
{BASE}

The patched disc
{PATCHED}

How to patch
  1. Check that your .bin matches the first set of hashes.
  2. Apply {PATCH} to it with xdelta3 or a program built on it, such as
     Delta Patcher. On the command line:
       xdelta3 -d -B 206218656 -s "original.bin" "{PATCH}" "Haunted Junction (English).bin"
  3. Make a text file "Haunted Junction (English).cue" beside the patched .bin, with these lines:
       FILE "Haunted Junction (English).bin" BINARY
         TRACK 01 MODE2/2352
           INDEX 01 00:00:00
  4. Open the .cue in your emulator.

Start the game from the beginning, not from a savestate: savestates of the Japanese disc or of an
earlier version of the patch carry old text and code. Memory card saves of the Japanese version keep working.

Tested in PCSX-Redux with a Japanese BIOS (SCPH-5500). Not tested on a real console.

Translation status
  Story and dialogue ............ translated
  How-to-play demos, profiles ... translated
  Menus and messages ............ translated
  Title, logos, graphics text ... translated (the emblem 聖 stays)
  Credits ....................... translated
  Voices ........................ Japanese; the dialogue boxes carry their text

Known issues
  - Short voice clips outside the dialogue boxes, such as calls during a match, have no subtitles.
  - The readings of eight staff names in the credits are best guesses.
  Report bugs at https://github.com/mtlgames/haunted-junction-en/issues (a savestate helps most).

Credits
  Translation, hacking and tools: minhnhattonthat.
  Made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
  Haunted Junction is (c) Nemu Mukudori / MediaWorks. This project is not affiliated with them.

Fonts
The English text and pictures are drawn in these fonts, used under the SIL Open Font License below:
Ark Pixel, Titan One, Anton, Bangers, Lilita One.

{LICENCES}