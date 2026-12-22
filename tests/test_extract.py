"""script/ gives the original text back byte for byte, covers every text range, and the checks notice when it does not.

Skipped on a clone without the disc or the BIOS."""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))


@unittest.skipUnless(any((ROOT / "rom").glob("*.bin")) and (ROOT / "tools/bios/scph5500.bin").is_file(),
                     "no dump in rom/ or no BIOS")
class ExtractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import recon_check
        recon_check.unpack()

    def test_roundtrip_and_coverage(self):
        import extract
        self.assertEqual(list(extract.problems()), [])

    @contextlib.contextmanager
    def copy(self):
        """extract.py working on a copy of script/; edit(file, id, **fields) changes an entry."""
        import extract
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "script"
            shutil.copytree(ROOT / "script", script)

            def edit(name, key, **fields):
                path = script / f"{name}.json"
                data = json.loads(path.read_text(encoding="utf-8"))
                entry = data[key] if isinstance(data, dict) else next(e for e in data if e["id"] == key)
                entry.update(fields)
                path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            with mock.patch.object(extract, "SCRIPT", script):
                yield extract, edit

    def test_a_changed_word_or_unused_line_is_noticed(self):
        for name, key, fields, want in (("10_menu", "w064", {"jp": "デーデ"}, "8007698"),
                                        ("knj", "MSG/HARU02.KNJ", {"unused": {}}, "HARU02"),
                                        ("lists", "8007B024", {"records": ["w064 88 16 -1 0 7"]}, "8007B024")):
            with self.subTest(name), self.copy() as (extract, edit):
                edit(name, key, **fields)
                self.assertTrue(any(want in p for p in extract.problems()), f"{name} {key}: not noticed")

    def test_a_changed_page_is_noticed(self):
        with self.copy() as (extract, edit):
            edit("04_win", "8007A3DC", jp="花子さーんっっ！\nまた来まーす。")
            self.assertTrue(any("KNJ" in p for p in extract.problems()))

    def test_rewrite_keeps_the_english(self):
        with self.copy() as (extract, edit), contextlib.redirect_stdout(io.StringIO()):
            edit("04_win", "8007A3DC", en="Hanako-saaan!", notes="ours", hint="stale", speaker="wrong")
            extract.write(force=False)
            self.assertEqual({e["id"]: e for e in extract.load("04_win")}["8007A3DC"]["speaker"], "wrong")
            extract.write(force=True)
            e = {e["id"]: e for e in extract.load("04_win")}["8007A3DC"]
            self.assertEqual((e["en"], e["notes"], e["hint"], e["speaker"]), ("Hanako-saaan!", "ours", "", "Kazumi"))

    def test_scan_finds_text_nobody_claims(self):
        """Hide one text of each kind from the map: the scan must report it."""
        import pages
        import textmap
        full = textmap.regions()
        for kind, start in (("page", 0x8007A20C), ("letters", 0x80076850), ("word record", 0x8007B024),
                            ("Shift-JIS", textmap.CARD_TITLE)):
            own = dict(full)
            a = start
            while own.get(a) == full[start]:
                del own[a]
                a += 1
            known = [(p, r) for p, r in pages.pages() if p != start]
            with self.subTest(kind), mock.patch.object(textmap, "regions", lambda own=own: own), \
                    mock.patch.object(pages, "pages", lambda known=known: known):
                self.assertIn((start, kind), [(x, k) for x, k, _ in textmap.suspects()])


if __name__ == "__main__":
    unittest.main()
