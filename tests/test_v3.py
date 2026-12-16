import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from vaptforge.web import application


class DashboardTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "workspace.db"
        self.client = TestClient(application(self.path), base_url="http://localhost")
        self.client.headers["X-Forge"] = "local"
        self.addCleanup(self.client.close)
        response = self.client.post("/api/projects", json={"name": "demo", "scope": "Test"})
        self.assertEqual(response.status_code, 200)

    def upload(self, filename, data, catalog=False):
        return self.client.post("/api/import", content=data,
                                params={"project": "demo", "filename": filename, "catalog": catalog})

    def data(self):
        return self.client.get("/api/workspace?project=demo").json()

    def test_formats(self):
        cases = [
            '<issues><issue><host>local</host><name>Test</name></issue></issues>',
            '<report><results><result><host>local</host><name>Note</name></result></results></report>',
            '<!DOCTYPE nmaprun><nmaprun><host><address addr="local"/></host></nmaprun>',
            '<OWASPZAPReport><site name="local"><alertitem><alert>Test</alert></alertitem></site></OWASPZAPReport>'
        ]
        for case in cases:
            self.assertEqual(self.upload("report.xml", case).status_code, 200)
        self.assertEqual(len(self.data()["records"]), 4)

    def test_xml_rejection(self):
        self.assertEqual(self.upload("sample.xml", "<!DOCTYPE x><x/>").status_code, 400)
        self.assertEqual(self.data()["records"], [])

    def test_catalog_and_export(self):
        self.upload("training.nessus", Path("tests/fixtures/training.nessus").read_bytes())
        self.upload("catalog.json", Path("tests/fixtures/catalog.json").read_bytes(), True)
        self.assertEqual(self.upload("bad.json", b"{}", True).status_code, 400)
        self.assertEqual(self.data()["records"][0]["advisories"][0]["score"], 6.5)
        for fmt, marker in (("html", b"Fictional lab"), ("pdf", b"%PDF"), ("json", b"2099-10001")):
            res = self.client.get("/api/workspace?project=demo&export=" + fmt)
            self.assertIn(marker, res.content)

    def test_stale_review(self):
        self.upload("manual.json", Path("tests/fixtures/manual.json").read_bytes())
        url = "/api/review?project=demo&number=1"
        body = dict(status="confirmed", severity="low", note="Reviewed", owner="Team", revision=0)
        self.assertEqual(self.client.post(url, json=body).status_code, 200)
        self.assertEqual(self.client.post(url, json=body).status_code, 400)
        self.assertEqual(self.data()["records"][0]["task"]["owner"], "Team")

    def test_local_browser_only(self):
        self.assertEqual(self.client.post("/api/projects", headers={"Origin":"https://other.example"}).status_code, 403)

    def test_upgrade_preserves_evidence(self):
        self.upload("manual.json", Path("tests/fixtures/manual.json").read_bytes())
        db = sqlite3.connect(self.path)
        db.executescript("DROP TABLE tasks; DROP TABLE catalog;")
        db.close()
        self.assertEqual(self.data()["records"][0]["asset"], "Placement portal")
