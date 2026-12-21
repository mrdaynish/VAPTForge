"""Local assessment rules. Import saved evidence only."""

import base64, hashlib, io, json, re, sqlite3, secrets
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from cvss import CVSS3, CVSS4, CVSSError
from PIL import Image
from . import store, intelligence, review
from .importers import parse

FLOW = {
    "Open": ["Under review", "Confirmed", "False positive"],
    "Under review": ["Confirmed", "False positive", "Open"],
    "Confirmed": ["In progress", "Ready for retest", "Risk accepted", "Under review"],
    "In progress": ["Ready for retest", "Risk accepted", "Confirmed"],
    "Ready for retest": ["Resolved", "Reopened", "In progress"],
    "Reopened": ["In progress", "Ready for retest", "Risk accepted"],
    "False positive": ["Under review"],
    "Risk accepted": ["Reopened"],
    "Resolved": ["Reopened"],
}
LEVELS = ["Unrated", "Info", "Low", "Medium", "High", "Critical"]
ACTIVE = ["Confirmed", "In progress", "Ready for retest", "Reopened"]
GROUPS = {
    "Assessment methodology": [
        "Record authorization and exclusions",
        "Agree scope, dates and reporting audience",
        "Document assessment limitations",
    ],
    "Host and network auditing": [
        "Reconcile supplied inventory with scope",
        "Review configuration evidence and ownership",
    ],
    "Host and network testing": [
        "Review authorized test records",
        "Document business impact and remediation owners",
    ],
    "Web application testing": [
        "Review role and permission evidence",
        "Document session and data protection results",
    ],
    "Delivery": [
        "Check sensitive evidence and export audience",
        "Record retest outcomes and outstanding risks",
    ],
}
TEMPLATES = [
    (
        "Incorrect role permissions",
        "Access control",
        "CWE-284",
        "An assigned role has permissions beyond its intended duties.",
        "Records may be changed without the owner’s approval.",
        "Enforce authorization for every protected operation and add role regression tests.",
        "Record the affected role and the sensitivity of the records.",
    ),
    (
        "Sensitive information in logs",
        "Data protection",
        "CWE-532",
        "Application logs include confidential values.",
        "Log readers may gain access to personal data.",
        "Remove confidential fields, restrict access and review retention.",
        "Identify who can read the logs and how long data remains.",
    ),
    (
        "Unprotected data in transit",
        "Transport",
        "CWE-319",
        "A documented data flow lacks transport protection.",
        "Confidential data may be exposed in transit.",
        "Require encrypted transport and verify configuration during release.",
        "Consider data sensitivity and the trust boundary.",
    ),
    (
        "Missing session expiration",
        "Session management",
        "CWE-613",
        "Sessions remain valid beyond the agreed timeout.",
        "Unattended sessions can retain access to protected functions.",
        "Enforce expiration on the server and verify logout behavior.",
        "Document session lifetime and account privileges.",
    ),
    (
        "Untrusted information in error messages",
        "Error handling",
        "CWE-209",
        "User-facing errors include unnecessary technical details.",
        "Internal information may be exposed to unintended readers.",
        "Return a reference ID and keep diagnostics in restricted logs.",
        "Classify the disclosed data before assigning severity.",
    ),
]


TEMPLATES.extend(
    [
        (
            "Excessive file permissions",
            "Access control",
            "CWE-732",
            "A resource grants broader access than the approved role policy.",
            "Unrelated accounts may read or change protected data.",
            "Apply least privilege and review inherited permissions.",
            "Compare the approved access matrix with effective permissions.",
        ),
        (
            "Secrets stored in clear text",
            "Data protection",
            "CWE-312",
            "A sensitive value is stored without appropriate protection.",
            "Anyone with read access may recover the value.",
            "Move secrets into managed storage and rotate exposed credentials.",
            "Record the location and access boundary without copying secrets.",
        ),
        (
            "Missing security event records",
            "Monitoring",
            "CWE-778",
            "Required events are absent from retained audit records.",
            "Responders may be unable to reconstruct an incident.",
            "Record the event, outcome, time and actor without sensitive content.",
            "Check log coverage and retention for the affected operation.",
        ),
        (
            "Overly detailed errors",
            "Information exposure",
            "CWE-209",
            "An error includes internal details beyond the intended audience.",
            "Internal data may be disclosed to users.",
            "Return a reference ID and retain details in protected logs.",
            "Document the audience and redact any private values.",
        ),
        (
            "Incomplete data removal",
            "Privacy",
            "CWE-459",
            "Temporary data remains after its intended use.",
            "Retained files may expose information after a session ends.",
            "Define cleanup on success and failure and enforce retention limits.",
            "Review data lifetime and access permissions.",
        ),
        (
            "Missing integrity verification",
            "Software updates",
            "CWE-353",
            "The delivery process lacks a required integrity check.",
            "Unapproved changes could reach downstream users.",
            "Verify authenticated release metadata before accepting updates.",
            "Confirm trust anchors and handling of failed verification.",
        ),
    ]
)


def templates():
    return [
        dict(
            zip(
                (
                    "title",
                    "category",
                    "cwe",
                    "description",
                    "impact",
                    "remedy",
                    "guidance",
                ),
                t,
            ),
            reference="https://cwe.mitre.org/data/definitions/" + t[2][4:] + ".html",
        )
        for t in TEMPLATES
    ]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(val, limit=5000):
    require(isinstance(val, str) and len(val) <= limit, "Check field length.")
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", val).strip()


def fields(d, keys):
    return {k: text(d[k]) for k in keys.split() if k in d}


def score(v):
    if not v:
        return None
    require(v.startswith(("CVSS:3.1/", "CVSS:4.0/")), "Use a CVSS 3.1 or 4.0 vector.")
    try:
        return (CVSS3 if v.startswith("CVSS:3") else CVSS4)(v).scores()[0]
    except (CVSSError, ValueError, KeyError, IndexError):
        raise ValueError("Incomplete or invalid CVSS vector.")


def band(n):
    if n is None:
        return "Unrated"
    return (
        "Critical"
        if n >= 9
        else "High" if n >= 7 else "Medium" if n >= 4 else "Low" if n else "Info"
    )


def project(name, scope):
    require(name and scope and len(name) <= 100, "Enter a name and assessment scope.")
    return dict(
        name=name,
        scope=scope,
        created=now(),
        records=[],
        assets={},
        checks={},
        log=[],
        files={},
        catalog={},
        imports=[],
        templates=[],
        archived=False,
    )


def audit(p, who, event, target, before, after):
    delta = {
        k: [before.get(k), after.get(k)]
        for k in sorted(set(before) | set(after))
        if before.get(k) != after.get(k)
    }
    review.append(
        p, dict(at=now(), actor=who, event=event, target=target, changes=delta)
    )


def key(r):
    norm = lambda s: " ".join(s.casefold().split())
    return norm(r["title"]), r["asset"].strip(), r["kind"]


def add(p, title, asset, evidence, source="Manual", kind="Finding"):
    require(
        title and asset and evidence,
        "A title, asset and supporting evidence are required.",
    )
    require(len(p["records"]) < 10000, "Workspace limit is 10,000 records.")
    stamp = now()
    r = dict(
        id=len(p["records"]) + 1,
        title=title,
        asset=asset,
        evidence=evidence,
        source=source,
        kind=kind,
        status="Open",
        severity="Unrated",
        first=stamp,
        last=stamp,
        history=[],
        sightings=[],
    )
    p["records"].append(r)
    p["assets"].setdefault(asset, {"name": asset, "criticality": "Unrated"})
    return r


def record(p, n):
    require(type(n) == int and 0 < n <= len(p["records"]), "Select an existing record.")
    return p["records"][n - 1]


def import_file(p, d, who):
    raw = decode(d["data"], 5000000)
    filename = text(d["filename"], 250)
    stamp = now()
    h = digest(raw)
    if h in [a["hash"] for a in p["imports"]]:
        return "Already imported. No changes."
    if d.get("catalog"):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(store.SCHEMA)
            db.row_factory = sqlite3.Row
            n = intelligence.load_catalog(db, p["name"], raw)
            p["catalog"] = {
                r["code"]: dict(r) for r in db.execute("select * from catalog")
            }
        for item in json.loads(raw.decode("utf-8-sig"))["vulnerabilities"]:
            row = p["catalog"][item["cveID"].upper()]
            for k in (
                "vendorProject",
                "product",
                "dateAdded",
                "dueDate",
                "knownRansomwareCampaignUse",
            ):
                if item.get(k):
                    row[k] = text(item[k], 250)
        p["catalogInfo"] = dict(filename=filename, loaded=stamp, sha256=h)
        audit(p, who, "Loaded catalog", filename, {}, dict(entries=n, hash=h))
        return f"Loaded {n} advisory entries"
    index = {}
    exact = {}
    for r in p["records"]:
        exact.setdefault((key(r), r["source"], r["evidence"]), r)
        index.setdefault(key(r), []).append(r)
    new = matched = 0
    for src, title, asset, ev in parse(raw, Path(filename).suffix.lower()):
        store.validate([src, title, asset])
        evidence = json.dumps(ev, ensure_ascii=False, sort_keys=True, indent=2)
        require(len(evidence) <= 50000, "Large evidence row. Reduce the report first.")
        inventory = src == "Nmap" or (
            src == "AccessMatrix" and ev["Verdict"] == "Matches"
        )
        temp = dict(
            title=title, asset=asset, kind="Inventory" if inventory else "Finding"
        )
        candidates = index.setdefault(key(temp), [])
        signature = (key(temp), src, evidence)
        r = exact.get(signature)
        if r:
            matched += 1
            if r.get("merged"):
                r = record(p, r["merged"])
            r["last"] = stamp
            if r["status"] in ("Resolved", "False positive", "Risk accepted"):
                r["recurring"] = True
        else:
            r = add(
                p, title, asset, evidence, src, "Inventory" if inventory else "Finding"
            )
            if candidates:
                r["possible"] = candidates[0].get("merged", candidates[0]["id"])
            exact[signature] = r
            candidates.append(r)
            new += 1
        r["sightings"].append(dict(at=stamp, filename=filename, hash=h))
        require(new + matched <= 10000, "Limit each file to 10,000 observations.")
    meta = dict(at=stamp, filename=filename, hash=h, new=new, matched=matched)
    p["imports"].append(meta)
    audit(p, who, "Imported report", filename, {}, meta)
    return f"{new} new · {matched} matched existing records"


DETAIL = "title asset category kind cwe reference description impact remedy owner due severity vector rationale criticality business approval approved proof"


def edit(p, d, who):
    data = fields(d, DETAIL)
    if d.get("id"):
        r = record(p, d["id"])
        require(not r.get("merged"), "Use the primary finding.")
        before = {k: r[k] for k in DETAIL.split() + ["status", "score"] if k in r}
    else:
        r = add(p, text(d["title"], 240), text(d["asset"], 240), text(d["evidence"]))
        before = {}
        for prior in p["records"][:-1]:
            if not prior.get("merged") and key(prior) == key(r):
                r["possible"] = prior["id"]
                break
    old = r["status"]
    state = d.get("status", old)
    require(state == old or state in FLOW[old], "That status change is not permitted.")
    r.update(data)
    require(
        r["title"] and r["asset"] and r["kind"] in ("Inventory", "Finding"),
        "Provide a title, asset and record type.",
    )
    require(
        r["kind"] == "Finding" or state in ("Open", "Under review"),
        "Return to review before changing to inventory.",
    )
    p["assets"].setdefault(r["asset"], dict(name=r["asset"], criticality="Unrated"))
    r["score"] = score(r.get("vector"))
    if r["score"] is not None and r["severity"] == "Unrated":
        r["severity"] = band(r["score"])
    require(r["severity"] in LEVELS, "Invalid rating.")
    if r.get("due"):
        date.fromisoformat(r["due"])
    note = text(d.get("note", ""))
    if before:
        require(len(note) >= 8, "Explain this change in a review note.")
    if r["score"] is not None and band(r["score"]) != r["severity"]:
        require(r.get("rationale"), "Explain your severity override.")
    if state in ACTIVE + ["Resolved", "Risk accepted"]:
        require(
            r["severity"] != "Unrated" and r.get("impact") and r.get("rationale"),
            "Provide severity, business impact and a rating justification.",
        )
    if state in ["In progress", "Ready for retest", "Resolved"]:
        require(
            r.get("owner") and r.get("remedy"),
            "Assign an owner and document remediation.",
        )
    if state == "Risk accepted":
        require(
            r.get("approval") and r.get("due"),
            "Record approval and the review deadline.",
        )
    decision = dict(
        at=now(), actor=who, status=state, note=note, severity=r["severity"]
    )
    if state != old and state in ("Resolved", "Reopened") and old == "Ready for retest":
        proof = fields(d, "retestDate after performed")
        require(
            len(proof.get("after", "")) >= 16
            and len(proof.get("performed", "")) >= 10
            and len(note) >= 12,
            "Document the fix, new evidence and retest decision.",
        )
        require(proof["after"] != r["evidence"], "Record fresh retest evidence.")
        require(
            proof.get("retestDate")
            and date.fromisoformat(proof["retestDate"]) <= date.today(),
            "Choose a valid retest date through today.",
        )
        decision.update(proof)
    if state in ("Reopened", "Under review"):
        r.pop("recurring", None)
    if old == "Resolved" and state == "Resolved":
        require(
            all(r.get(k) == before.get(k) for k in ["asset", "remedy", "title"]),
            "Reopen before altering the verified fix or asset.",
        )
    r["status"] = state
    r["history"].append(decision)
    after = {k: r[k] for k in DETAIL.split() + ["status", "score"] if k in r}
    audit(
        p,
        who,
        "Reviewed" if before else "Created",
        f"VF-{r['id']:03}",
        before,
        {**after, **decision},
    )
    return "Finding saved"


def decode(value, limit):
    require(
        isinstance(value, str) and len(value) < limit * 1.4 + 8, "File is too large."
    )
    raw = base64.b64decode(value, validate=True)
    require(0 < len(raw) <= limit, "Empty file or size limit exceeded.")
    return raw


def image(value):
    raw = decode(value, 5000000)
    try:
        with Image.open(io.BytesIO(raw), formats=["PNG", "JPEG"]) as im:
            require(im.width * im.height <= 16000000, "Image exceeds 16 megapixels.")
            im.thumbnail((1800, 1800))
            clean = im.convert("RGB")
            clean.info.clear()
            out = io.BytesIO()
            clean.save(out, format="PNG")
            return out.getvalue()
    except (OSError, Image.DecompressionBombError):
        raise ValueError("Choose a valid PNG or JPEG.")


META = "scope client assessor type start end exclusions authorization limitations classification summary version company retention method audience"


def change(p, action, d, who):
    if action in ("compare", "advisory"):
        return review.act(p, action, d, who)
    if action == "rebuildMatches":
        count = 0
        for r in p["records"]:
            if r.get("possible"):
                main = record(p, r["possible"])
                if key(main) != key(r) or r["kind"] != main["kind"]:
                    r.pop("possible")
                    count += 1
        audit(p, who, "Cleared stale matches", "Queue", {}, {"count": count})
        return f"{count} stale links removed"
    if action == "edit":
        return edit(p, d, who)
    if action == "import":
        return import_file(p, d, who)
    if action == "merge":
        r = record(p, d["id"])
        require(r.get("possible") and not r.get("merged"), "No pending match.")
        link = r.pop("possible")
        require(type(d.get("merge")) is bool, "Choose a decision.")
        if not d["merge"]:
            r.setdefault("distinct", {})[str(link)] = "Kept separate"
        if d.get("merge"):
            main = record(p, link)
            require(
                r["asset"].strip() == main["asset"].strip()
                and r["kind"] == main["kind"],
                "Asset and record type must match.",
            )
            require(not main.get("merged"), "Review the primary finding first.")
            r["merged"] = link
            main["last"] = max(main["last"], r["last"])
            for child in p["records"]:
                for k in ["merged", "possible"]:
                    if child.get(k) == r["id"]:
                        child[k] = link
        audit(
            p,
            who,
            "Merged" if r.get("merged") else "Kept separate",
            str(r["id"]),
            {},
            dict(primary=link),
        )
    elif action == "profile":
        data = fields(d, META)
        require(data.get("scope"), "Scope is required.")
        if data.get("start") and data.get("end"):
            require(data["end"] >= data["start"], "End date must follow start.")
        if data.get("retention"):
            date.fromisoformat(data["retention"])
        audit(p, who, "Engagement", p["name"], {k: p.get(k) for k in data}, data)
        p.update(data)
    elif action == "asset":
        data = fields(d, "name criticality owner boundary notes")
        require(data.get("name"), "Enter the asset name.")
        audit(p, who, "Asset", data["name"], p["assets"].get(data["name"], {}), data)
        p["assets"][data["name"]] = data
    elif action == "check":
        name = text(d["name"], 160)
        require(name, "Name the assessment item.")
        data = fields(d, "state note reference owner due")
        if data.get("due"):
            date.fromisoformat(data["due"])
        if d.get("recordId"):
            linked = record(p, int(d["recordId"]))
            require(
                linked["kind"] == "Finding", "Select a finding, not an inventory item."
            )
            data["recordId"] = linked.get("merged", linked["id"])
        require(
            data.get("state") in ("Completed", "Pending", "Blocked", "Not applicable"),
            "Choose a coverage status.",
        )
        if data["state"] != "Pending":
            require(data.get("note"), "Record the outcome or reason.")
        data.update(at=now(), actor=who)
        audit(p, who, "Coverage", name, p["checks"].get(name, {}), data)
        p["checks"][name] = data
    elif action == "template":
        data = fields(
            d, "title description impact remedy category cwe guidance reference"
        )
        require(
            data.get("title") and data.get("remedy"), "Add a title and remediation."
        )
        p["templates"].append(data)
        audit(p, who, "Template", data["title"], {}, data)
    elif action == "attach":
        raw = image(d["data"])
        keyfile = secrets.token_hex(10)
        parent = d.get("id", 0)
        if parent:
            record(p, parent)
        info = dict(
            id=parent,
            caption=text(d["caption"], 300),
            stage=text(d["stage"], 50),
            hash=digest(raw),
            at=now(),
            actor=who,
        )
        require(info["caption"], "Describe this attachment.")
        if not parent and info["stage"] == "Logo":
            for k in list(p["files"]):
                if p["files"][k]["stage"] == "Logo":
                    del p["files"][k]
        p["files"][keyfile] = {**info, "data": base64.b64encode(raw).decode()}
        audit(p, who, "Attached", keyfile, {}, info)
    elif action == "removeFile":
        f = p["files"].pop(d["file"])
        audit(p, who, "Removed image", d["file"], {"hash": f["hash"]}, {})
    elif action == "archive":
        p["archived"] = not p["archived"]
        audit(p, who, "Archive", p["name"], {}, dict(archived=p["archived"]))
    else:
        raise ValueError("Unknown action.")
    return "Changes saved"


def view(p):
    public = {k: v for k, v in p.items() if k not in ("files", "catalog", "records")}
    public["catalog"] = {
        "count": len(p["catalog"]),
        "version": next(iter(p["catalog"].values()), {}).get("version"),
    }
    public["files"] = {
        k: {a: b for a, b in f.items() if a != "data"} for k, f in p["files"].items()
    }
    public["records"] = []
    public["coverage"] = review.coverage(p)
    public["related"] = review.related(p["records"])
    public["analytics"] = review.summary(
        [r for r in p["records"] if not r.get("merged") and r["kind"] == "Finding"]
    )
    for r in p["records"]:
        codes = review.codes(r)
        public["records"].append(
            {
                **r,
                "advisories": [
                    dict(
                        p["catalog"].get(c, dict(code=c)),
                        decision=review.decision(r, c, p),
                    )
                    for c in codes
                ],
            }
        )
    return public


def migrate(path):
    """Read a local v3 database without writing to it."""
    out = {}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        for row in db.execute("select * from projects"):
            name = row["name"]
            p = project(name, row["scope"])
            p["archived"] = bool(
                db.execute("select 1 from archived where project=?", (name,)).fetchone()
            )
            snapshot = store.snapshot(db, name)
            p["catalog"] = {
                x["code"]: dict(x)
                for x in db.execute("select * from catalog where project=?", (name,))
            }
            for old in snapshot["records"]:
                r = add(
                    p,
                    old["title"],
                    old["asset"],
                    json.dumps(
                        old["evidence"], ensure_ascii=False, sort_keys=True, indent=2
                    ),
                    old["source"],
                    "Inventory" if old["source"] == "Nmap" else "Finding",
                )
                r.update(
                    legacyId=old["id"],
                    first=old["created"],
                    last=old["created"],
                    history=old["history"],
                    severity=old["severity"].title(),
                    status={
                        "retest": "Ready for retest",
                        "dismissed": "False positive",
                    }.get(old["status"], old["status"].title()),
                )
                r.update(fields(old.get("task", {}), "owner due remedy"))
                r["sightings"].append(
                    dict(
                        filename=old["filename"], at=old["created"], hash=old["digest"]
                    )
                )
            p["imports"] = [
                dict(filename=a["filename"], at=a["created"], hash=a["digest"])
                for a in db.execute("select * from imports where project=?", (name,))
            ]
            audit(
                p, "Migration", "Imported v3", name, {}, dict(count=len(p["records"]))
            )
            out[name] = p
    return out
