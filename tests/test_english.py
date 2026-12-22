"""The English build step: what it may change in the EXE, typing scripts, letter sheets, and text that does not fit.

Works on the EXE alone (no disc is built). Skipped on a clone without the disc, the BIOS or armips. What the texts look
like in the game is checked by tools/marker_check.py."""
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

READY = (any((ROOT / "rom").glob("*.bin")) and (ROOT / "tools/bios/scph5500.bin").is_file()
         and (ROOT / "tools/armips").is_dir())
# tools/asm/text.asm: the instructions it replaces outside its own space
HOOKS = {0x8003A064: 1, 0x800239FC: 1, 0x800360D8: 1, 0x80032AC0: 1, 0x80032B70: 8}


@unittest.skipUnless(READY, "no dump in rom/, no BIOS or no armips")
class EnglishTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import exe
        import marker
        import menus
        import pages
        import recon_check
        import story
        recon_check.unpack()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        tree = Path(cls.tmp.name) / "tree"
        for p in pages.TREE.rglob("*"):
            if p.is_dir():
                (tree / p.relative_to(pages.TREE)).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pages.TREE / exe.NAME, tree / exe.NAME)
        cls.exe, cls.base = exe.Exe(tree), exe.BASE
        cls.exe.text_code()
        cls.pages = story.insert(tree, cls.exe, marker.story_texts())
        menus.insert(tree, cls.exe, marker.menu_texts())
        cls.before_asm = bytes(cls.exe.data)
        cls.exe.save()
        cls.after = cls.exe.path.read_bytes()

    def changed(self, old, new):
        return {i + self.base for i in np.flatnonzero(np.frombuffer(old, np.uint8) != np.frombuffer(new, np.uint8))}

    def test_exe_keeps_its_size(self):
        self.assertEqual(len(self.after), len(self.exe.old))

    def test_code_changes_only_at_the_hooks(self):
        import exe
        allowed = {a + k for a, n in HOOKS.items() for k in range(4 * n)}
        allowed |= set(range(exe.TEXT_CODE, exe.TEXT_CODE + exe.TEXT_SIZE))
        self.assertLessEqual(self.changed(self.before_asm, self.after), allowed)
        for lo, hi, what in self.exe.writes:
            self.assertFalse(allowed & set(range(lo, hi)), what)

    def test_other_changes_are_declared_text_writes(self):
        declared = {a for lo, hi, _ in self.exe.writes for a in range(lo, hi)}
        self.assertLessEqual(self.changed(self.exe.old, self.before_asm), declared)

    def test_overlapping_writes_are_refused(self):
        lo, _, _ = self.exe.writes[0]
        with self.assertRaises(ValueError):
            self.exe.write(lo, b"x", "test")

    def test_scripts_keep_voices_waits_and_calls(self):
        """A rewritten script types every line of its pages; all its other tokens stay, in order."""
        import story
        n = 0
        for name in story.names():
            for e in story.load(name):
                for a, old in e["scripts"].items():
                    old = bytes.fromhex(old)
                    new = story.rewrite(int(a, 16), old, e["id"], self.pages)
                    rest = iter([t for t in story.tokens(new) if t[0] > 0x10 and t[0] != 0xFE])
                    for t in story.tokens(old):
                        if t[0] > 0x10 and t[0] != 0xFE:
                            self.assertIn(t, rest, a)  # consumes the iterator: a subsequence test
                    if b"\xfb" not in old and e["id"] != "80078D2C":  # one page, not Hanako's call in parts
                        lines = sum(t[0] == 0xFE for t in story.tokens(new))
                        self.assertEqual(lines, len(self.pages[e["id"]].rows), a)
                    n += 1
        self.assertGreater(n, 100)

    def test_sheet_gives_the_phrase_back(self):
        import font
        import menus
        import spawn
        sheet = menus.Sheet("test")
        for text, bold in (("Memory card", False), ("OPTIONS", True), ("Memory card in slot 1", False)):
            pic = font.menu(text, bold)
            got = np.zeros_like(pic)
            for k, i in enumerate(sheet.add(text, bold, 0)):
                if i:
                    _, u, v, w, h = spawn.anims()[i]
                    self.assertEqual((w, h), (16, 16))  # the sheet's last column and row are smaller in the game
                    got[:, 16 * k:16 * k + 16] = sheet.px[v:v + 16, u:u + 16]
            self.assertTrue((got == pic).all(), text)

    def test_full_sheet_is_refused(self):
        import menus
        sheet = menus.Sheet("test")
        with self.assertRaises(ValueError):
            for k in range(400):
                sheet.add(f"{k} {k * 7919}", False, 0)

    def test_text_that_does_not_fit_is_refused(self):
        import menus
        import story
        typed = next(e for e in story.load("03_talk"))
        whole = next(e for e in story.load("08_credits"))
        with self.assertRaises(ValueError):
            story.Page(typed, "One box only.")
        with self.assertRaises(ValueError):
            story.Page(typed, "\n\n".join(["Line.\nLine.\nLine."] * 6))
        with self.assertRaises(ValueError):
            story.Page(whole, "Line.\n" * whole["lines"] + "One more.")
        with self.assertRaises(ValueError):
            story.Page(typed, "W" * 60 + "\n\n.\n\n.\n\n.")
        name = next(e for e in menus.load() if e["place"] == "name")
        with self.assertRaises(ValueError):
            menus.check(name, "Hanako of the Toilet")

    def test_page_records_point_at_the_lines(self):
        import story
        for i, page in list(self.pages.items())[:20]:
            f, _, n, row = struct.unpack_from("4B", self.after, int(i, 16) - self.base)
            self.assertLess(f, 0xFC)
            self.assertEqual((n, row), (len(page.rows), 0))
            self.assertLessEqual(n, story.PAGE_ROWS)


if __name__ == "__main__":
    unittest.main()
