import base64
import json
import tempfile
import unittest
from pathlib import Path
from datetime import date
from fastapi.testclient import TestClient
from vaptforge import assessment as a, review
from vaptforge.delivery import export, projection
from vaptforge.vault import Vault, write_guard
from vaptforge.studio import application


class Review(unittest.TestCase):
    def setUp(self):
        self.p = a.project("Lab", "Authorized lab")
        self.r = a.add(self.p, "Access review", "Lab/A", "CVE-2025-12345")

    def act(self, action, **kw):
        return a.change(self.p, action, kw, "Reviewer")

    def test_separate(self):
        a.add(self.p, "Access-review", "Lab/A", "Other")
        a.add(self.p, "Access-review", "Lab/a", "Other")
        self.assertEqual(len(a.view(self.p)["related"]), 1)
        self.act("compare", id=2, primary=1, merge=False, note="Different issue")
        self.assertFalse(a.view(self.p)["related"])
        with self.assertRaises(ValueError):
            self.act(
                "compare", id=2, primary=1, merge=True, note="Old pair no longer valid"
            )

    def test_merge(self):
        a.add(self.p, "New title", "Lab/A", "Also CVE-2025-12345")
        self.act("compare", id=2, primary=1, merge=True, note="Same incident")
        self.assertEqual(self.p["records"][1]["merged"], 1)
        self.assertEqual(len(projection(self.p, "Internal")["rows"]), 1)
        self.assertTrue(review.verify(self.p)["ok"])

    def test_advisory_context(self):
        self.act(
            "advisory",
            id=1,
            code="CVE-2025-12345",
            verdict="Applicable",
            note="Recorded evidence",
        )

        def decision():
            return a.view(self.p)["records"][0]["advisories"][0]["decision"]

        self.assertFalse(decision()["stale"])
        row = dict(
            cveID="CVE-2025-12345",
            vulnerabilityName="Local title",
            product="Test product",
        )

        def load(items):
            data = base64.b64encode(
                json.dumps(dict(vulnerabilities=items)).encode()
            ).decode()
            self.act("import", filename="local.json", catalog=True, data=data)

        load([row])
        self.assertTrue(decision()["stale"])
        self.assertEqual(self.r["status"], "Open")
        with self.assertRaises(ValueError):
            load([row, row])
        self.assertEqual(self.p["catalog"][row["cveID"]]["product"], "Test product")

    def test_evidence_block(self):
        self.p["files"]["image"] = dict(id=1, data="YQ==", hash=a.digest(b"a"))
        self.assertTrue(review.manifest(self.p, 1)["ok"])
        self.p["files"]["image"]["data"] = "Yg=="
        with self.assertRaisesRegex(ValueError, "Integrity"):
            export(self.p, "Internal", "pdf")

    def test_legacy(self):
        self.p["log"].append(dict(event="Prior event"))
        self.assertTrue(review.verify(self.p)["baselinePending"])
        self.act("profile", scope="Lab", summary="Written narrative")
        self.assertEqual(a.view(self.p)["summary"], "Written narrative")
        self.assertEqual(review.verify(self.p)["legacy"], 1)
        self.assertTrue(review.verify(json.loads(json.dumps(self.p)))["ok"])
        self.p["log"][0]["event"] = "changed"
        self.assertFalse(review.verify(self.p)["ok"])

    def test_method(self):
        self.act(
            "check",
            name="Lab item",
            state="Completed",
            owner="Lead",
            due="2026-12-01",
            note="Reviewed",
        )
        self.assertEqual(review.coverage(self.p)[-1]["missing"], ["Lab item"])
        self.act(
            "check", name="Lab item", state="Completed", recordId="1", note="Reviewed"
        )
        self.assertFalse(review.coverage(self.p)[-1]["missing"])
        with self.assertRaises(ValueError):
            self.act("check", name="Other", recordId="99", state="Pending")

    def test_kpi_and_scope(self):
        self.r.update(
            status="Confirmed",
            severity="High",
            owner="Team",
            first="2026-12-01",
            due="2026-12-03",
            approved="Yes",
        )
        a.add(self.p, "Private", "Other", "Hidden").update(
            status="Confirmed", owner="Unpublished"
        )
        s = review.summary([self.r], date(2026, 12, 10))
        self.assertEqual((s["late"], s["ages"]["8–30"], s["high"]), (1, 1, 1))
        self.assertEqual(projection(self.p, "Executive")["priorities"]["active"], 1)
        self.assertNotIn(b"Unpublished", export(self.p, "Executive", "html"))
        self.assertNotIn(b"Team", export(self.p, "Portfolio", "json"))
        self.assertTrue(export(self.p, "Executive", "pdf").startswith(b"%PDF"))


class Access(unittest.TestCase):
    pw = "Strong test password!7"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.vf4"

    def test_conflict(self):
        one = Vault(self.path)
        one.open(self.pw, new=True)
        two = Vault(self.path)
        two.open(self.pw)
        with write_guard(self.path):
            with self.assertRaises(ValueError):
                one.commit(one.data)
        one.commit(one.data)
        with self.assertRaises(ValueError):
            two.commit(two.data)
        self.assertEqual(two.data["revision"], 1)

    def test_api(self):
        with TestClient(
            application(self.path),
            base_url="http://localhost",
            headers={"X-Forge": "local"},
        ) as c:

            def post(action, **data):
                return c.post("/api/" + action, json=dict(actor="Tester", **data))

            token = post("initialize", password=self.pw, confirm=self.pw).json()[
                "token"
            ]
            c.headers["X-Session"] = token
            post("issue", current=self.pw, revision=1).raise_for_status()
            self.assertTrue(post("read").json()["recovery"])
            post("revoke", current=self.pw, revision=1).raise_for_status()
            self.assertFalse(post("read").json()["recovery"])
            post("create", name="Lab", scope="Test", revision=1).raise_for_status()
            self.assertTrue(post("verify", project="Lab", revision=2).json()["ok"])
            post("lock")
            self.assertEqual(post("verify", project="Lab", revision=2).status_code, 401)
            for _ in range(5):
                self.assertEqual(post("unlock", password="wrong").status_code, 400)
            response = post("unlock", password="wrong")
            self.assertEqual(response.status_code, 429)
            self.assertGreater(int(response.headers["Retry-After"]), 0)
