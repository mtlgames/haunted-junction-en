"""The phase-8 tour's own rules: no two texts share a number, every case lands on a sheet, repeated shots are dropped."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
try:
    import tour
except ImportError as e:  # the emulator pool belongs to the skill, which a clone may not have
    tour, WHY = None, str(e)


@unittest.skipIf(tour is None, "the skill is not installed")
class Tour(unittest.TestCase):
    def test_numbers(self):
        ids = [f"{p:08X}/{r}" for p in range(0x80078000, 0x80078400, 4) for r in range(16)]
        ids += [f"{p:08X}:{n}" for p in range(0x80076000, 0x80076400, 4) for n in range(64)] + [f"w{n:03d}" for n in range(130)]
        self.assertEqual(len({tour.number(i) for i in ids}), len(ids))

    def test_every_case_on_one_sheet(self):
        cases = ["talk_a", "talk_b", "menu_1", "menu_2", "menu_3", "menu_4", "title", "opening_1", *tour.flows(), *tour.STRESS]
        sheets = tour.group(cases, {"talk_a": "", "talk_b": ""})
        self.assertEqual(sorted(c for part in sheets.values() for c in part), sorted(cases))
        self.assertTrue(all(len(p) <= tour.TILES[False] for p in sheets.values()))

    def test_repeats_and_blanks_dropped(self):
        with tempfile.TemporaryDirectory() as d:
            frames = np.zeros((4, 40, 40, 3), np.uint8)
            frames[1:, :20, :20] = 200   # frame 0 is blank, 1 and 2 are equal, 3 has more on it
            frames[3, 20:, 20:] = 200
            files = [Path(d) / f"f{k}.png" for k in range(4)]
            for f, im in zip(files, frames):
                Image.fromarray(im).save(f)
            self.assertEqual(tour.different(files, 0.01), [files[1], files[3]])
            self.assertEqual(tour.different(files, 0.01, "0,0,20,20"), [files[1]])
            self.assertEqual(tour.different(files[:1], 0.01), files[:1])


if __name__ == "__main__":
    unittest.main()
