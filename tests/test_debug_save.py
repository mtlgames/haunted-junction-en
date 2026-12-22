"""The memory card editor (tools/debug/save.py) on a made-up card: no disc needed."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools/debug"))
import save  # noqa: E402


def card():
    """What the game writes for one save: Mutsuki, stage 3, easy."""
    c = bytearray(0x20000)
    c[:2], c[0x8A:0x96], c[0x2000:0x2002] = b"MC", b"BISLPS-00668", b"SC"
    data = bytes([1, 3, 0, 1, 0, 2]) + save.EMPTY * 2
    data += bytes(127 - len(data))
    for o in save.COPIES:
        c[o:o + 128] = data + bytes([save.xor(data)])
    return bytes(c)


class SaveTest(unittest.TestCase):
    def test_check_byte_as_the_game_writes_it(self):
        self.assertEqual(card()[0x2200 + 127], 0x01)

    def test_edit(self):
        new = save.make(card(), ["kazumi,30,2,7", "-", "haruto,33"])
        for o in save.COPIES:
            self.assertEqual(new[o:o + 18].hex(), "021e07010202" + "ff0000000000" + "002100010002")
            self.assertEqual(save.xor(new[o:o + 128]), 0)
        self.assertEqual(new[:0x2200], card()[:0x2200])
        self.assertEqual(new[0x2380:], card()[0x2380:])

    def test_same_slots_give_the_same_card(self):
        self.assertEqual(save.make(card(), ["mutsuki,3,0,0"]), card())

    def test_refuses(self):
        for spec in ("nobody,3", "haruto,34", "haruto,3,3", "haruto,3,0,8"):
            with self.assertRaises(SystemExit):
                save.record(spec)
        broken = bytearray(card())
        broken[0x2281] ^= 1
        with self.assertRaises(SystemExit):
            save.check(broken)


if __name__ == "__main__":
    unittest.main()
