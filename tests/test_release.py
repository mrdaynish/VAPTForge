import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from vaptforge import store
from vaptforge.web import application


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "database with spaces.sqlite3"
        self.client = self.enter_client(self.path)

    def enter_client(self, path):
        client = TestClient(application(path), base_url="http://localhost",
                            headers={"X-Forge": "local"})
        client.__enter__()
        self.addCleanup(client.__exit__, None, None, None)
        return client

    def create(self):
        response = self.client.post("/api/projects", json={"name": "Review", "scope": "Portal"})
        self.assertEqual(response.status_code, 200)

    def upload(self, payload, filename="report.json"):
        return self.client.post("/api/import", params={"project":"Review", "filename":filename},
                                content=payload)

    def test_database_readiness(self):
        self.assertEqual(self.client.get("/api/health").json()["database"], "ready")
        self.path.write_bytes(b"invalid sqlite database" * 50)
        self.assertEqual(self.client.get("/api/health").status_code, 503)
        self.assertEqual(self.client.get("/api/projects").status_code, 503)

    def test_invalid_database_releases_connection(self):
        # Retain a reference so garbage collection cannot hide a leaked handle.
        self.path.write_bytes(b"invalid sqlite database" * 50)
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        with patch.object(store.sqlite3, "connect", return_value=db):
            with self.assertRaises(sqlite3.DatabaseError):
                store.connect(self.path)
        with self.assertRaises(sqlite3.ProgrammingError):
            db.cursor()
        self.path.unlink()

    def test_absent_database(self):
        self.path.unlink()
        self.assertEqual(self.client.get("/api/health").status_code, 503)
        self.assertFalse(self.path.exists())

    def test_backup_and_archive(self):
        self.assertEqual(self.client.get("/api/projects").json(), [])
        self.create()
        self.upload(Path("tests/fixtures/manual.json").read_bytes())
        self.client.post("/api/archive?project=Review&hide=true")
        self.assertEqual(self.client.get("/api/projects").json(), [])
        path = self.path.with_name("restored.sqlite3")
        path.write_bytes(self.client.get("/api/backup").content)
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())
        restored = self.enter_client(path)
        self.assertEqual(restored.get("/api/archived").json(), ["Review"])
        restored.post("/api/archive?project=Review&hide=false")
        self.assertEqual(len(restored.get("/api/projects").json()), 1)
        self.assertEqual(len(restored.get("/api/workspace?project=Review").json()["records"]), 1)

    def test_same_file_concurrently(self):
        self.create()
        payload = Path("tests/fixtures/manual.json").read_bytes()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(self.upload, [payload]*4))
        self.assertTrue(all(r.status_code == 200 for r in results))
        self.assertEqual(len(self.client.get("/api/workspace?project=Review").json()["records"]), 1)

    def test_two_reviewers(self):
        self.create()
        self.upload(Path("tests/fixtures/manual.json").read_bytes())
        def review(owner):
            return self.client.post("/api/review?project=Review&number=1",
                json=dict(status="confirmed", severity="medium", note=owner, owner=owner, revision=0))
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(review, ["A","B"]))
        self.assertEqual(sorted(r.status_code for r in responses), [200,400])
        row = self.client.get("/api/workspace?project=Review").json()["records"][0]
        self.assertEqual(len(row["history"]), 1)
        self.assertEqual(row["task"]["owner"], row["history"][0]["note"])

    def test_burp_schema(self):
        self.create()
        payload = b"""<?xml version="1.0"?>
        <!DOCTYPE issues [
          <!ELEMENT issues (issue*)>
          <!ATTLIST issues burpVersion CDATA "">
        ]>
        <issues><issue><name>Review</name><host>portal.example</host></issue></issues>"""
        self.assertEqual(self.upload(payload, "issues.xml").status_code, 200)
        self.assertEqual(self.upload(b'<!DOCTYPE issues [<!ENTITY a "text">]><issues/>', "a.xml").status_code, 400)

    def test_limits_and_invalid_imports(self):
        self.create()
        for payload in (b"x"*5000001, b"[]", b"bad", b"{}"):
            self.assertEqual(self.upload(payload).status_code, 400)
        self.assertEqual(self.client.get("/api/workspace?project=Review").json()["records"], [])

    def test_rejected_task_rolls_back(self):
        self.create()
        self.upload(Path("tests/fixtures/manual.json").read_bytes())
        response = self.client.post("/api/review?project=Review&number=1",
            json=dict(status="resolved", severity="high", note="Unexpected", owner="Jane", revision=0))
        self.assertEqual(response.status_code, 400)
        row = self.client.get("/api/workspace?project=Review").json()["records"][0]
        self.assertNotIn("task", row)
        self.assertEqual(row["history"], [])
