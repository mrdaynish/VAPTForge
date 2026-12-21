"""Offline bulletin matching by explicit CVE identifier."""

import json
import re

CVE = re.compile(r"\bCVE-[0-9]{4}-[0-9]{4,}\b", re.I)


def load_catalog(db, project, data):
    doc = json.loads(data.decode("utf-8-sig"))
    if not isinstance(doc, dict) or not isinstance(doc.get("vulnerabilities"), list):
        raise ValueError("Expected an object with a vulnerabilities array")
    version = str(doc.get("catalogVersion", "Local snapshot"))[:100]
    entries = []
    seen = set()
    for row in doc["vulnerabilities"]:
        if not isinstance(row, dict):
            raise ValueError("Invalid bulletin entry")
        code = str(row.get("cveID", "")).upper()
        if not CVE.fullmatch(code) or not row.get("vulnerabilityName"):
            raise ValueError("Provide cveID and vulnerabilityName for each entry")
        if code in seen:
            raise ValueError("Duplicate advisory identifier: " + code)
        seen.add(code)
        score = row.get("cvss")
        if score is not None and (
            type(score) not in (int, float) or not 0 <= score <= 10
        ):
            raise ValueError("CVSS must be a number from 0 to 10")
        entries.append(
            (
                project,
                code,
                str(row["vulnerabilityName"])[:500],
                str(row.get("requiredAction", ""))[:3000],
                score,
                version,
            )
        )
    if not entries:
        raise ValueError("Empty catalog")
    with db:
        db.execute("DELETE FROM catalog WHERE project=?", (project,))
        db.executemany("INSERT INTO catalog VALUES (?,?,?,?,?,?)", entries)
    return len(entries)


def enrich(db, project, items):
    catalog = {
        row["code"]: dict(row)
        for row in db.execute("SELECT * FROM catalog WHERE project=?", (project,))
    }
    for item in items:
        content = item["title"] + " " + json.dumps(item["evidence"], ensure_ascii=False)
        codes = sorted(set(CVE.findall(content.upper())))
        item["advisories"] = [catalog.get(code, {"code": code}) for code in codes]
    return {
        "count": len(catalog),
        "version": next(iter(catalog.values()), {}).get("version"),
    }
