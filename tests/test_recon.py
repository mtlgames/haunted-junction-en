"""The recon notes still match the disc (skipped on a clone without the disc or the BIOS)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402


class ReconTest(unittest.TestCase):
    @unittest.skipIf(disc.missing(), f"missing: {disc.missing()}")
    def test_notes_match_disc(self):
        import recon_check
        self.assertEqual(recon_check.problems(), [])


if __name__ == "__main__":
    unittest.main()
