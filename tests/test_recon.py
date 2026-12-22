"""The recon notes still match the disc (skipped on a clone without the disc or the BIOS)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))


class ReconTest(unittest.TestCase):
    def test_notes_match_disc(self):
        if not any((ROOT / "rom").glob("*.bin")) or not (ROOT / "tools/bios/scph5500.bin").is_file():
            self.skipTest("no dump in rom/ or no BIOS")
        import recon_check
        self.assertEqual(recon_check.problems(), [])


if __name__ == "__main__":
    unittest.main()
