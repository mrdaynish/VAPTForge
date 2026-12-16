"""One local SQLite file. Every import and review is a single transaction."""
import hashlib
import json
import sqlite3
from pathlib import Path

from .intelligence import enrich

from .importers import parse, validate

STATES = ("open", "confirmed", "dismissed", "retest", "resolved")
SEVERITIES = ("unrated", "info", "low", "medium", "high", "critical")
SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    name TEXT PRIMARY KEY, scope TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS archived (
    project TEXT PRIMARY KEY REFERENCES projects(name)
);
CREATE TABLE IF NOT EXISTS catalog (
    project TEXT REFERENCES projects(name), code TEXT, title TEXT, action TEXT,
    score REAL, version TEXT, PRIMARY KEY(project, code)
);
CREATE TABLE IF NOT EXISTS tasks (
    record INTEGER PRIMARY KEY REFERENCES records(id), owner TEXT, due TEXT, remedy TEXT
);
CREATE TABLE IF NOT EXISTS imports (
    project TEXT REFERENCES projects(name), digest TEXT, filename TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(project, digest)
);
CREATE TABLE IF NOT EXISTS records (
    id INTEGER PRIMARY KEY, project TEXT NOT NULL, digest TEXT NOT NULL,
    source TEXT, title TEXT, asset TEXT, evidence TEXT,
    status TEXT DEFAULT 'open', severity TEXT DEFAULT 'unrated',
    FOREIGN KEY(project, digest) REFERENCES imports(project, digest)
);
CREATE TABLE IF NOT EXISTS history (
    seq INTEGER PRIMARY KEY, record INTEGER REFERENCES records(id),
    status TEXT, severity TEXT, note TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def connect(path):
    path.parent.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(path, timeout=10)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
    except BaseException:
        # The caller's closing() only takes ownership after connect returns.
        db.close()
        raise
    return db


def create(db, project, scope):
    validate([project, scope])
    with db:
        db.execute("INSERT INTO projects VALUES (?, ?)", (project, scope))


def scope_of(db, project):
    row = db.execute("SELECT scope FROM projects WHERE name=?", (project,)).fetchone()
    if row is None:
        raise ValueError("Unknown workspace. Run projects or create first.")
    return row[0]


def ingest(db, project, path):
    scope_of(db, project)
    with path.open("rb") as stream:
        data = stream.read(5_000_001)
    return ingest_bytes(db, project, path.name, data)


def ingest_bytes(db, project, filename, data):
    scope_of(db, project)
    path = Path(filename)
    if len(data) > 5_000_000:
        raise ValueError("Report exceeds 5 MB")
    digest = hashlib.sha256(data).hexdigest()
    with db:
        added = db.execute("INSERT OR IGNORE INTO imports(project,digest,filename) VALUES (?,?,?)",
                           (project, digest, path.name))
        if not added.rowcount:
            return 0
        count = 0
        for source, title, asset, evidence in parse(data, path.suffix.lower()):
            validate([source, title, asset])
            if count >= 10000:
                raise ValueError("Maximum 10,000 observations per file")
            db.execute("""INSERT INTO records(project,digest,source,title,asset,evidence)
                          VALUES (?,?,?,?,?,?)""",
                       (project, digest, source, title, asset, json.dumps(evidence, ensure_ascii=False)))
            count += 1
    return count


def review(db, project, number, status, severity, note, task=None, revision=None):
    validate([note])
    if status not in STATES or (severity and severity not in SEVERITIES):
        raise ValueError("Unknown status or severity")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM records WHERE project=? AND id=?", (project, number)).fetchone()
        if not row:
            raise ValueError("Observation missing from this workspace")
        current = db.execute("SELECT COUNT(*) FROM history WHERE record=?", (number,)).fetchone()[0]
        if revision is not None and revision != current:
            raise ValueError("Another review was saved. Refresh and try again.")
        if task is not None:
            db.execute("INSERT OR REPLACE INTO tasks VALUES (?,?,?,?)",
                       (number, task.owner, task.due, task.remedy))
        if status == "resolved" and row["status"] not in ("retest", "resolved"):
            raise ValueError("Move to retest before recording a resolution")
        severity = severity or row["severity"]
        db.execute("UPDATE records SET status=?, severity=? WHERE id=?", (status, severity, number))
        db.execute("INSERT INTO history(record,status,severity,note) VALUES (?,?,?,?)",
                   (number, status, severity, note))


def snapshot(db, project):
    with db:
        db.execute("BEGIN")
        scope = scope_of(db, project)
        records = {}
        for row in db.execute("""SELECT r.*, i.filename, i.created FROM records r
                                JOIN imports i USING(project,digest) WHERE project=? ORDER BY id""", (project,)):
            item = dict(row)
            item["evidence"] = json.loads(item["evidence"])
            item["history"] = []
            records[item["id"]] = item
        for event in db.execute("""SELECT h.* FROM history h JOIN records r ON h.record=r.id
                                   WHERE r.project=? ORDER BY seq""", (project,)):
            records[event["record"]]["history"].append(dict(event))
        for task in db.execute("SELECT t.* FROM tasks t JOIN records r ON t.record=r.id WHERE r.project=?", (project,)):
            records[task["record"]]["task"] = dict(task)
        catalog = enrich(db, project, records.values())
    return {"project": project, "scope": scope, "records": list(records.values()), "catalog": catalog}
