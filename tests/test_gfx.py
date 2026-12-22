"""The redrawn graphics (tools/gfx.py): every survey row has its English, nothing outside the text changed, and the build
step writes exactly those pixels. Needs the original disc; how it looks is checked by eye (work/qa/gfx, phase 8)."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))


@unittest.skipUnless(any((ROOT / "rom").glob("*.bin")), "no dump in rom/")
class GfxTest(unittest.TestCase):
    def setUp(self):
        import gfx
        import recon_check
        recon_check.unpack()
        self.gfx = gfx

    def test_every_row_is_redrawn_and_only_there(self):
        self.assertEqual(self.gfx.check(), 0)

    def test_insert_writes_the_redraws_and_nothing_else(self):
        import exe as exe_
        gfx = self.gfx
        with tempfile.TemporaryDirectory() as d:
            files = [exe_.NAME] + [w for w, _, size in gfx.TEXTURES.values() if size is None]
            for f in files:
                (Path(d) / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(gfx.TREE / f, Path(d) / f)
            exe = exe_.Exe(d)
            gfx.insert(d, exe)
            exe.save(asm=False)
            for name in gfx.TEXTURES:
                mask, new = gfx.edit(name)
                old, now = gfx.load(name), gfx.load(name, d)
                self.assertTrue(np.array_equal(now, np.where(mask, new, old)), name)
            before, after = (np.frombuffer((Path(p) / exe_.NAME).read_bytes(), np.uint8) for p in (gfx.TREE, d))
            changed = np.nonzero(before != after)[0] + exe_.BASE
            spans = [(w + 16, s[0] * s[1] // 2) for w, _, s in gfx.TEXTURES.values() if s] + [(a, 8) for a in gfx.FRAMES]
            self.assertTrue(all(any(a <= c < a + n for a, n in spans) for c in changed))

    def test_moved_cells_stay_inside_their_texture_and_apart(self):
        gfx = self.gfx
        for name, frames in (("COMBO", [a for a in gfx.FRAMES if a < 0x80073600]),
                             ("CBA", [a for a in gfx.FRAMES if a >= 0x80073600])):
            h, w = gfx.load(name).shape
            used = np.zeros((h, w), int)
            for a in frames:
                r = bytes.fromhex(gfx.FRAMES[a][1])
                self.assertTrue(r[0] + r[5] <= w and r[1] + r[6] <= h, hex(a))
                used[r[1]:r[1] + r[6], r[0]:r[0] + r[5]] += 1
            self.assertLessEqual(used.max(), 1, name)


if __name__ == "__main__":
    unittest.main()
