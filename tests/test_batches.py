"""The adapter of tools/batches.py: script/ survives a load and write, limits are the build's, routes hold every line."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import batches  # noqa: E402


class BatchesTest(unittest.TestCase):
    def setUp(self):
        self.entries = batches.index()

    def bad(self, key, en):
        return " ".join(batches.problems(self.entries[key], en, []))

    def test_load_and_write_change_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            for path, doc, entries in batches.docs():
                self.assertFalse(any("\n" in e["jp"] + e["en"] for e in entries))
                if path.stem == "10_menu":  # only the card title is loaded, so the doc keeps its line breaks
                    self.assertEqual([e["id"] for e in entries], ["card_title"])
                out = Path(d) / path.name
                batches.write_doc(out, doc)
                self.assertEqual(out.read_bytes(), path.read_bytes().replace(b"\r\n", b"\n"), path.name)

    def test_limits(self):
        page = "8007A20C"  # one box
        self.assertEqual(self.bad(page, "Fine."), "")
        self.assertIn("4 lines", self.bad(page, "a\\nb\\nc\\nd"))
        self.assertIn("does not fit", self.bad(page, "W" * 60))
        self.assertIn("does not fit", self.bad("8007849C", "one box where the original has four"))
        self.assertIn("stub", self.bad(page, "W" * 22 + " so"))  # one word a line: nothing to even out
        self.assertIn("does not fit", self.bad("w021", "Haruto Hojo the First"))
        self.assertIn("unencodable", self.bad("w021", "Ω"))
        self.assertIn("Japanese left", self.bad("w021", "はると"))
        with self.assertRaises(ValueError):
            batches.menus.card_title("x" * 33)

    def test_wrap(self):
        font, w = batches.font, 224
        for text in ["mm " * k + "so" for k in range(5, 40)] + [e["en"] for e in self.entries.values() if "boxes" in e]:
            for part in text.replace(batches.NEWLINE, "\n").split("\n"):
                lines, full = font.wrap(part, w), font.fill(part, w)
                self.assertEqual(" ".join(lines), part)
                self.assertEqual(len(lines), len(full))
                self.assertLessEqual(max(map(font.width, lines)), w)
                if font.width(full[-1]) >= w * font.SHORT:
                    self.assertEqual(lines, full)

    def test_routes(self):
        story = [e for p, _, es in batches.docs() if p.stem[:2] in ("02", "03", "04", "05") for e in es]
        routes = [batches.route(story, lead) for lead in batches.LEADS]
        self.assertEqual({e["id"] for r in routes for e in r}, {e["id"] for e in story})
        for lead, r in zip(batches.LEADS, routes):
            for e in r:
                for other in set(batches.LEADS) - {lead}:
                    self.assertFalse(e["scene"].endswith((f"to {other}", f"{other}'s story")), e["scene"])


if __name__ == "__main__":
    unittest.main()
