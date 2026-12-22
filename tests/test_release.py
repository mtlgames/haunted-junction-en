"""The release's README: every blank filled in, every font of the build licensed. Needs neither the disc nor the skill."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import release  # noqa: E402


class ReleaseTest(unittest.TestCase):
    def test_every_font_has_its_licence(self):
        named = set(re.findall(r"`fonts/([\w-]+)-OFL\.txt`", (ROOT / "docs/fonts.md").read_text(encoding="utf-8")))
        there = {p.name.removesuffix("-OFL.txt") for p in (ROOT / "fonts").glob("*-OFL.txt")}
        self.assertEqual(set(release.FONTS), named)
        self.assertEqual(named, there)

    def test_licences_hold_every_notice_and_the_text_once(self):
        text = release.licences()
        for owner in ("TakWolf", "Rodrigo Fuenzalida", "Anton Project", "Bangers Project", "Juan Montoreano"):
            self.assertIn(owner, text)
        self.assertEqual(text.count("PERMISSION & CONDITIONS"), 1)
        self.assertIn("THE FONT SOFTWARE IS PROVIDED", text)

    def test_readme_is_filled_in(self):
        small = ROOT / "rom.sha1"  # any file: its hashes stand in for a disc's
        text = release.readme("1.0", Path("Some_v1.0.xdelta"), small, small)
        self.assertNotRegex(text, r"\{[A-Z]+\}")
        self.assertIn("patch v1.0\n", text)
        self.assertEqual(text.count("Some_v1.0.xdelta"), 2)
        self.assertEqual(text.count("SHA-1:  "), 2)

    def test_the_readmes_name_the_pinned_dump(self):
        pinned = re.findall(r"(?m)^[0-9a-f]{40}\b", (ROOT / "rom.sha1").read_text(encoding="utf-8"))
        self.assertEqual(len(pinned), 1)
        self.assertIn(pinned[0], (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
