import base64
import io
import os
import sqlite3
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from vaptforge import assessment as a, store
from vaptforge.studio import application
from vaptforge.vault import Vault, unseal
from vaptforge.delivery import export, projection


def encoded(raw):
    return base64.b64encode(raw).decode()


class Workflow(unittest.TestCase):
    def setUp(self):
        self.p = a.project("Example", "Scope")
        self.actor = "Test reviewer"

    def act(self, action, **d):
        return a.change(self.p, action, d, self.actor)

    def add(self, **d):
        self.act(
            "edit",
            title="Private finding",
            asset="Private host",
            evidence="Original only",
            **d,
        )

    def test_reimport(self):
        raw = (
            (Path(__file__).parent / "fixtures/access-matrix.csv")
            .read_bytes()
            .replace(b"\r\n", b"\n")
        )
        for content in [raw, raw, raw.replace(b"\n", b"\r\n")]:
            self.act("import", filename="a.csv", data=encoded(content))
        self.assertEqual(len(self.p["records"]), 4)
        self.assertEqual(len(self.p["records"][0]["sightings"]), 2)
        self.assertEqual(self.p["records"][0]["kind"], "Inventory")

    def test_candidate(self):
        self.add()
        self.add()
        self.assertEqual(self.p["records"][1]["possible"], 1)
        self.act("merge", id=2, merge=True)
        self.assertEqual(self.p["records"][1]["merged"], 1)

    def test_decision_and_task_history(self):
        self.add()
        for state in ["Resolved", "Ready for retest", "Confirmed"]:
            with self.assertRaises(ValueError):
                self.act("edit", id=1, status=state, note="Not enough")
        self.act(
            "edit",
            id=1,
            status="Confirmed",
            owner="A",
            severity="High",
            rationale="Impact confirmed",
            impact="Records affected",
            note="Verified evidence.",
        )
        self.act(
            "edit",
            id=1,
            status="Ready for retest",
            owner="B",
            remedy="Updated policy",
            note="Handed over for review.",
        )
        self.assertEqual(self.p["log"][-1]["changes"]["owner"], ["A", "B"])
        with self.assertRaises(ValueError):
            self.act("edit", id=1, status="Resolved", note="done")
        self.act(
            "edit",
            id=1,
            status="Resolved",
            note="Reviewed new outcomes.",
            retestDate=a.date.today().isoformat(),
            after="Both checks now pass.",
            performed="Updated role rules.",
        )
        self.assertEqual(self.p["records"][0]["status"], "Resolved")

    def test_scoring(self):
        self.assertEqual(a.score("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"), 9.8)
        self.assertEqual(
            a.score("CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H"),
            10,
        )
        with self.assertRaises(ValueError):
            a.score("CVSS:4.0/AV:L")

    def test_approval_and_portfolio(self):
        self.add(
            status="Confirmed",
            severity="High",
            rationale="Sensitive context",
            impact="Private impact",
        )
        with self.assertRaises(ValueError):
            projection(self.p, "Client")
        self.act("edit", id=1, approved="Yes", note="Private reviewer note")
        for fmt in ["json", "html", "docx", "pdf"]:
            data = export(self.p, "Portfolio", fmt)
            self.assertTrue(len(data) > 100)
            if fmt == "docx":
                data = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml")
            self.assertNotIn(b"Private host", data)
        self.assertNotIn(b"Private reviewer note", export(self.p, "Client", "html"))
        self.assertIn(b"Private reviewer note", export(self.p, "Internal", "html"))

    def test_images(self):
        stream = io.BytesIO()
        Image.new("RGB", (120, 60), "teal").save(stream, format="PNG")
        self.add()
        self.act(
            "attach",
            id=1,
            data=encoded(stream.getvalue()),
            stage="After",
            caption="Edited image",
        )
        f = next(iter(self.p["files"].values()))
        self.assertEqual(a.digest(base64.b64decode(f["data"])), f["hash"])
        self.assertNotIn("data", next(iter(a.view(self.p)["files"].values())))
        for fmt in ("pdf", "docx", "html"):
            self.assertTrue(export(self.p, "Internal", fmt, photos=True))

    def test_load(self):
        data = (
            "Actor,Owner,Action,Method,HTTP,Expected,Observed,Verdict\n"
            + "".join(
                f"User{i},Owner,Read,GET,200,Deny,Allow,Mismatch\n"
                for i in range(10000)
            )
        ).encode()
        self.act("import", filename="rows.csv", data=encoded(data))
        self.assertEqual(len(a.view(self.p)["records"]), 10000)


class Studio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "forge.sqlite3"
        self.c = TestClient(
            application(self.path),
            base_url="http://localhost",
            headers={"X-Forge": "local"},
        )
        self.c.__enter__()
        self.addCleanup(self.c.__exit__, None, None, None)
        self.pw = "Disposable test passphrase!5"

    def post(self, action, **kw):
        return self.c.post("/api/" + action, json={"actor": "Review team", **kw})

    def init(self):
        res = self.post("initialize", password=self.pw, confirm=self.pw, legacy=True)
        self.assertEqual(res.status_code, 200, res.text)
        self.c.headers["X-Session"] = res.json()["token"]

    def test_lock(self):
        self.init()
        self.assertEqual(self.post("read").status_code, 200)
        self.post("lock")
        self.assertEqual(self.post("read").status_code, 401)
        self.assertEqual(
            self.post("unlock", password="Incorrect passphrase").status_code, 400
        )
        self.assertEqual(self.post("unlock", password=self.pw).status_code, 200)

    def test_policy_and_legacy_access(self):
        from vaptforge.vault import seal, derive
        for bad in ["A1!aaaa","no-upper1!","NO-LOWER1!","NoNumber!","Missing1","No Symb1"]:
            self.assertEqual(self.post("initialize",password=bad,confirm=bad).status_code,400)
        good="B7!craft"
        self.assertEqual(self.post("initialize",password=good,confirm=good).status_code,200)
        path=self.path.with_suffix(".vf4")
        data,_,_=unseal(path.read_bytes(),good)
        old="legacy only phrase"
        salt=os.urandom(16)
        path.write_bytes(seal(data,derive(old,salt),salt))
        self.assertEqual(self.post("unlock",password=old).status_code,200)
        restored=Vault(self.path.parent/"old.vf4")
        restored.open(old,True,backup=path.read_bytes())
        self.assertNotEqual(restored.salt,salt)

    def test_recovery_is_bound_and_one_use(self):
        self.init()
        rev=self.post("read").json()["revision"]
        self.assertEqual(self.post("issue",current="NotCorrect!9",revision=rev).status_code,400)
        key=self.post("issue",current=self.pw,revision=rev).json()["secret"]
        second=self.post("issue",current=self.pw,revision=rev).json()["secret"]
        path=self.path.with_suffix(".vf4")
        slot=self.path.with_suffix(".vf4.recovery")
        original=slot.read_bytes()
        self.assertNotIn(bytes.fromhex(second.replace("-","")),original)
        self.assertNotIn(second,self.post("read").text)
        self.post("lock")
        self.assertEqual(self.post("issue",current=self.pw,revision=rev).status_code,401)
        before=path.read_bytes()
        new="NewTest!9"
        def reset(code):
            return self.post("recover",recovery=code,password=new,confirm=new).status_code
        self.assertEqual(reset(key),400)
        self.assertEqual(reset("0"*64),400)
        self.assertEqual(reset(None),400)
        slot.write_bytes(original[:-1]+bytes([original[-1]^1]))
        self.assertEqual(reset(second),400)
        self.assertEqual(path.read_bytes(),before)
        slot.write_bytes(original)
        self.assertEqual(reset(second),200)
        self.assertFalse(slot.exists())
        slot.write_bytes(original)
        self.assertEqual(reset(second),400)
        self.assertEqual(self.post("unlock",password=self.pw).status_code,400)
        self.assertEqual(self.post("unlock",password=new).status_code,200)

    def test_change_revokes_session_and_old_key(self):
        self.init()
        rev=self.post("read").json()["revision"]
        self.post("issue",current=self.pw,revision=rev)
        for current,new,status in [("WrongTest!9","Valid123!",400),(self.pw,"test1234",400),(self.pw,"ChangeMe9!",200)]:
            self.assertEqual(self.post("change",revision=rev,current=current,password=new,confirm=new).status_code,status)
        self.assertEqual(self.post("read").status_code,401)
        self.assertFalse(self.c.get("/api/status").json()["recovery"])
        self.assertEqual(self.post("unlock",password="ChangeMe9!").status_code,200)

    def test_origin(self):
        self.assertEqual(
            self.c.post(
                "/api/read", json={}, headers={"Origin": "https://example.org"}
            ).status_code,
            403,
        )

    def test_migration_and_backup(self):
        db = store.connect(self.path)
        store.create(db, "Confidential name", "Secret scope")
        store.ingest_bytes(
            db,
            "Confidential name",
            "record.json",
            b'[{"title":"Observation","asset":"App","evidence":"Baseline"}]',
        )
        db.close()
        before = self.path.read_bytes()
        self.init()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertNotIn(
            b"Confidential name", self.path.with_suffix(".vf4").read_bytes()
        )
        rev = self.post("read").json()["revision"]
        pw = "Different backup passphrase!5"
        data = self.post("backup", password=pw, confirm=pw, revision=rev).content
        v = Vault(self.path.parent / "restore.vf4")
        v.open(pw, True, backup=data)
        self.assertEqual(
            v.data["projects"]["Confidential name"]["records"][0]["legacyId"], 1
        )
        with self.assertRaises(ValueError):
            unseal(data[:-1] + bytes([data[-1] ^ 1]), pw)
        v.expiry = time.monotonic() - 1
        v.expire()
        self.assertIsNone(v.key)

    def test_migration_closes_legacy_database(self):
        db = store.connect(self.path)
        store.create(db, "Legacy", "Scope")
        db.close()

        connections = []
        connect = sqlite3.connect

        def tracked_connect(*args, **kwargs):
            connection = connect(*args, **kwargs)
            connections.append(connection)
            return connection

        with patch("vaptforge.assessment.sqlite3.connect", side_effect=tracked_connect):
            self.assertIn("Legacy", a.migrate(self.path))

        with self.assertRaises(sqlite3.ProgrammingError):
            connections[0].cursor()

    def test_stale_and_rollback(self):
        self.init()
        self.post("create", name="One", scope="Authorized", revision=1)
        self.assertEqual(
            self.post("archive", project="One", revision=1).status_code, 400
        )
        self.assertEqual(
            self.post(
                "edit",
                project="One",
                revision=2,
                title="X",
                asset="Y",
                evidence="Z",
                status="Resolved",
            ).status_code,
            400,
        )
        self.assertEqual(self.post("read").json()["workspace"]["records"], [])
