"""The disc rebuild: identical with no edits, and an edit (also one that grows a file) changes that file alone.

Skipped on a clone without the disc or mkpsxiso."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402

GROWN = "MSG4/ASDM01.KNJ"  # the first file after the EXE, so every later file moves


@unittest.skipUnless(build.ROM.is_file() and (ROOT / "tools/mkpsxiso").is_dir(), "no dump in rom/ or no mkpsxiso")
class BuildTest(unittest.TestCase):
    def test_identity(self):
        want, got = build.identity()
        self.assertEqual(got, want)

    def test_grown_file_leaves_the_rest_alone(self):
        marker = b"MARKER" * 1000

        def grow(tree):
            path = tree / GROWN
            path.write_bytes(path.read_bytes() + marker)

        with build.workdir() as a, build.workdir() as b:
            old = build.unpack(build.ROM, a)
            new = build.unpack(build.make(b / "grown.bin", [grow]), b)
            self.assertEqual(build.files(new), build.files(old))
            changed = {f for f in build.files(old) if (old / f).read_bytes() != (new / f).read_bytes()}
            self.assertEqual(changed, {GROWN})
            self.assertEqual((new / GROWN).read_bytes(), (old / GROWN).read_bytes() + marker)

    def test_unknown_file_is_refused(self):
        with build.workdir() as folder, self.assertRaises(SystemExit):
            build.make(folder / "x.bin", [lambda tree: (tree / "MSG/NEW.KNJ").write_bytes(b"x")])


if __name__ == "__main__":
    unittest.main()
