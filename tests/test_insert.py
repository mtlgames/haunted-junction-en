"""The finished English disc, read back (tools/insert_check.py), and proof that the check sees broken builds.

Builds its own image, so a stale build/ can't pass. Skipped on a clone without the disc, the BIOS or the tools."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402


@unittest.skipIf(disc.missing(), f"missing: {disc.missing()}")
class InsertTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build
        import insert_check
        cls.check = insert_check
        folder = build.workdir()
        cls.built = insert_check.Built(folder.__enter__())
        cls.addClassCleanup(folder.__exit__, None, None, None)

    def test_the_build_is_clean(self):
        self.assertEqual(list(self.built.problems()), [])

    def broken(self, a, data):
        """Problems when the EXE holds data at address a."""
        e, at = bytearray(self.built.new.exe), a - self.check.BASE
        self.assertNotEqual(bytes(e[at:at + len(data)]), data, "the test changes nothing")
        e[at:at + len(data)] = data
        return list(self.built.exe_problems(bytes(e)))

    def assertSeen(self, bad, text):
        self.assertTrue(any(text in b for b in bad), f"{text!r} not in {bad[:5]}")

    def test_stray_write(self):
        self.assertSeen(self.broken(0x80077300, b"\x12\x34"), "outside writes and allowed ranges")

    def test_header(self):
        self.assertSeen(self.broken(self.check.BASE + 0x10, b"\0\0\0\0"), "header")

    def test_write_to_a_wrong_place(self):
        b = self.built
        same = b.old.at(0x80077300, 4)
        writes = [*b.writes, b.writes[0]._replace(lo=0x80077300, hi=0x80077304, what="test", old=same, new=same)]
        self.assertSeen(list(self.check.check_exe(b.old, b.new, writes, b.asm)), "test: 80077300 is no place for it")

    def logged(self, **change):
        """Problems when the build's log says something else about its first write."""
        b = self.built
        return list(self.check.check_exe(b.old, b.new, [b.writes[0]._replace(**change), *b.writes[1:]], b.asm))

    def test_write_over_other_bytes_than_the_original(self):
        self.assertSeen(self.logged(old=bytes(b ^ 1 for b in self.built.writes[0].old)), "expects orig")

    def test_write_that_did_not_last(self):
        self.assertSeen(self.logged(new=bytes(b ^ 1 for b in self.built.writes[0].new)), "overwritten later")

    def test_code_outside_the_hooks(self):
        b = self.built
        self.assertSeen(list(self.check.check_exe(b.old, b.new, b.writes, b.asm | {0x80020000: 0})), "outside its hooks")

    def test_hook_that_is_gone(self):
        self.assertSeen(self.broken(0x8003A064, bytes(4)), "not what text.asm assembles to, first at 8003A064")

    def test_broken_text_code(self):
        a = self.check.exe_.TEXT_CODE + 8
        self.assertSeen(self.broken(a, bytes(x ^ 0xFF for x in self.built.new.at(a, 4))), f"first at {a:08X}")

    def test_wrong_outline_colour(self):
        self.assertSeen(self.broken(self.check.exe_.PALETTES + 4, b"\xff\x7f"), "text palette 0: the outline is 7FFF")

    def test_number_of_continues_in_a_wrong_place(self):
        import menus
        self.assertSeen(self.broken(menus.TRIES_X, struct.pack("<h", 300)), "the number and the word are at x [300, ")

    def test_japanese_left_in_the_data(self):
        self.assertSeen(self.broken(0x80077300, "たすけて".encode("cp932")), "80077300: Shift-JIS text 'たすけて'")

    def test_page_that_shows_other_lines(self):
        a = int(self.check.entries()[0]["id"], 16)
        f, line, n, row = self.built.new.at(a, 4)
        self.assertSeen(self.broken(a, bytes([f, line + 1, n, row])), f"page {a:08X}")

    def test_old_page_left_in_place(self):
        a = 0x80078D2C  # Hanako's call
        self.assertSeen(self.broken(a, self.built.old.at(a, 4)), f"page {a:08X}")

    def moved(self):
        now = self.check.scripts_now(self.built.new)
        s = next(s for s, a in now.items() if a != s)
        return s, now[s], self.check.script_refs()[s][0]

    def test_stale_pointer(self):
        s, _, ref = self.moved()
        old = self.built.old.at(ref, 4)
        self.assertSeen(self.broken(ref, old), f"{s:08X}")

    def test_stale_pointer_built_far_apart(self):
        s, _, _ = self.moved()
        lui = struct.pack("<I", 0x3C040000 | s + 0x8000 >> 16)
        code = lui + bytes(4 * 20) + struct.pack("<I", 0x24840000 | s & 0xFFFF)  # more than find_refs() follows
        self.assertSeen(self.broken(0x80030000, code), f"still builds {s:08X}")

    def test_script_that_types_too_little(self):
        s, a, _ = self.moved()
        e, at = self.built.new, a
        while not 1 < e.at(at, 1)[0] <= 0x10:
            at += 1 + self.check.textmap.SCRIPT_ARGS.get(e.at(at, 1)[0], 0)
        self.assertSeen(self.broken(at, bytes([e.at(at, 1)[0] - 1])), f"script {s:08X}: types")

    def test_script_that_lost_its_voice(self):
        import story
        for e in self.check.entries():
            for s, old in e["scripts"].items():
                if b"\xf9" in bytes.fromhex(old):
                    at = self.check.scripts_now(self.built.new)[int(s, 16)]
                    for t in story.tokens(self.built.new.at(at, 600)):
                        if t[0] == 0xF9:
                            break
                        at += len(t)
                    group = self.built.new.at(at + 1, 1)[0]
                    self.assertSeen(self.broken(at + 1, bytes([group ^ 1])), f"script {s}: a voice")
                    return
        self.fail("no script has a voice")

    def test_swapped_menu_words(self):
        import spawn
        a = spawn.WORD_TABLE + 4 * 110
        self.assertSeen(self.broken(a, self.built.new.at(spawn.WORD_TABLE + 4 * 127, 4)), "w110: not the pixels")

    def test_screen_that_loads_the_wrong_sheet(self):
        import menus
        a = menus.SHEETS[1][4][0]
        self.assertSeen(self.broken(a, bytes([menus.KANA])), "does not load")

    def test_old_menu_line_left_in_place(self):
        import menus
        e = next(e for e in menus.load() if ":" in e["id"] and e["place"] != "original")
        a, first = e["id"].split(":")
        at = int(a, 16) + 12 * int(first)
        self.assertSeen(self.broken(at, self.built.old.at(at, 12)), e["id"])

    def test_kept_menu_word_that_shows_other_letters(self):
        import spawn
        a = spawn.WORD_TABLE + 4 * 97  # (PUSH START)
        self.assertSeen(self.broken(a, self.built.new.at(spawn.WORD_TABLE + 4 * 96, 4)), "word 97: 4 letters")

    def test_disc_file_changed_by_mistake(self):
        b, name = self.built, "MSG/HARU0D.KNJ"  # in no table: the build leaves it alone
        path = b.new.tree / name
        old = path.read_bytes()
        self.addCleanup(path.write_bytes, old)
        path.write_bytes(old[:-1] + bytes([old[-1] ^ 1]))
        self.assertEqual(list(self.check.check_files(b.old, b.new)), [f"{name} changed, but no English goes there"])

    def test_file_left_japanese(self):
        b, name = self.built, "CNFG/MEINT.TEX"
        path = b.new.tree / name
        new = path.read_bytes()
        self.addCleanup(path.write_bytes, new)
        path.write_bytes((b.old.tree / name).read_bytes())
        self.assertEqual(list(self.check.check_files(b.old, b.new)),
                         [f"{name} should hold English, but is the original"])
        self.assertTrue(list(self.check.check_pictures(b.old, b.new)))


if __name__ == "__main__":
    unittest.main()
