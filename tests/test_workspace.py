import json
import tempfile
import unittest
from pathlib import Path

from vaptforge import store
from vaptforge.report import render


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db = store.connect(self.root / "test.sqlite3")
        self.addCleanup(self.db.close)
        store.create(self.db, "lab", "Example")
        store.create(self.db, "other", "Separate")

    def rows(self):
        return store.snapshot(self.db, "lab")["records"]

    def test_imports(self):
        for file, expected in [("access-matrix.csv", 4), ("recondiff.html", 6),
                               ("advisorycheck.html", 6), ("manual.json", 1)]:
            self.assertEqual(store.ingest(self.db, "lab", Path("tests/fixtures", file)), expected)
        self.assertEqual(len(self.rows()), 17)
        self.assertTrue(all(row["status"] == "open" for row in self.rows()))

    def test_repeat_and_scope(self):
        path = Path("tests/fixtures/manual.json")
        store.ingest(self.db, "lab", path)
        copy = self.root / "copy.json"
        copy.write_bytes(path.read_bytes())
        self.assertEqual(store.ingest(self.db, "lab", copy), 0)
        self.assertEqual(store.ingest(self.db, "other", copy), 1)
        self.assertEqual(len(self.rows()), 1)

    def test_partial_failure(self):
        path = self.root / "bad.json"
        path.write_text('[{"title":"a","asset":"b","evidence":"c"},{}]')
        with self.assertRaises(ValueError):
            store.ingest(self.db, "lab", path)
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM imports").fetchone()[0], 0)

    def test_evidence_and_retest(self):
        store.ingest(self.db, "lab", Path("tests/fixtures/manual.json"))
        with self.assertRaises(ValueError):
            store.review(self.db, "lab", 1, "resolved", None, "Premature")
        for status in ["confirmed", "retest", "resolved"]:
            store.review(self.db, "lab", 1, status, "low", "Example note")
        self.assertEqual(len(self.rows()[0]["history"]), 3)
        self.assertEqual(self.rows()[0]["status"], "resolved")

    def test_isolation(self):
        store.ingest(self.db, "lab", Path("tests/fixtures/manual.json"))
        with self.assertRaises(ValueError):
            store.review(self.db, "other", 1, "confirmed", None, "wrong workspace")

    def test_html_escaping(self):
        path = self.root / "row.json"
        path.write_text(json.dumps([dict(title="<img src=x>", asset="demo", evidence="</script>")]))
        store.ingest(self.db, "lab", path)
        report = render(store.snapshot(self.db, "lab"))
        self.assertIn("&lt;img src=x&gt;", report)
        self.assertNotIn("<img src=x>", report)

    def test_unknown_header(self):
        path = self.root / "other.csv"
        path.write_text("title,asset\na,b\n")
        with self.assertRaises(ValueError):
            store.ingest(self.db, "lab", path)
