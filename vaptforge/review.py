"""Local review metrics. No target connections or automatic confirmations."""

from collections import Counter, defaultdict
from datetime import date
import hashlib, json, re, base64

ZERO = "0" * 64


def fingerprint(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def link(prev, event):
    return fingerprint([prev, {k: v for k, v in event.items() if k != "digest"}])


def baseline(p):
    if "auditHead" not in p:
        p["legacyEvents"] = len(p["log"])
        prev = ZERO
        for event in p["log"]:
            event["digest"] = prev = link(prev, event)
        p["auditHead"] = prev


def append(p, event):
    baseline(p)
    event["digest"] = p["auditHead"] = link(p["auditHead"], event)
    p["log"].append(event)


def verify(p):
    prev = ZERO
    errors = []
    legacy = "auditHead" not in p
    for i, event in enumerate(p["log"], 1):
        prev = link(prev, event)
        if not legacy and event.get("digest") != prev:
            errors.append(f"Activity entry {i}")
    if not legacy and prev != p["auditHead"]:
        errors.append("Activity head")
    files = []
    for k, f in p["files"].items():
        try:
            actual = hashlib.sha256(
                base64.b64decode(f["data"], validate=True)
            ).hexdigest()
        except (ValueError, TypeError):
            actual = None
        if not actual or actual != f["hash"]:
            errors.append("Attachment " + k)
        files.append(
            dict(
                key=k,
                record=f["id"],
                sha256=f["hash"],
                verified=bool(actual and actual == f["hash"]),
            )
        )
    return dict(
        ok=not errors,
        errors=errors,
        entries=len(p["log"]),
        head=prev,
        legacy=len(p["log"]) if legacy else p.get("legacyEvents", 0),
        baselinePending=legacy,
        files=files,
    )


def manifest(p, revision):
    summary = verify(p)
    return dict(
        **summary,
        revision=revision,
        workspace=fingerprint(p["name"]),
        records=[dict(id=r["id"], sha256=fingerprint(r)) for r in p["records"]],
        imports=[i["hash"] for i in p["imports"]],
    )


def codes(r):
    from .intelligence import CVE

    return sorted(
        set(
            CVE.findall(
                " ".join(
                    str(r.get(k, ""))
                    for k in ("title", "reference", "description", "evidence")
                ).upper()
            )
        )
    )


def norm(s):
    return " ".join(re.findall(r"\w+", s.casefold()))


def related(rows):
    # One representative per identifier per asset. Preserve path and port case.
    index = {}
    out = []
    for r in rows:
        if r.get("merged") or r["kind"] != "Finding":
            continue
        asset = r["asset"].strip()
        keys = [("title", norm(r["title"]))] + [("CVE", c) for c in codes(r)]
        for kind, value in keys:
            if not value:
                continue
            first = index.setdefault((asset, kind, value), r)
            if first is r or r.get("possible") or first.get("possible"):
                continue
            if str(first["id"]) in r.get("distinct", {}):
                continue
            out.append(
                dict(
                    id=r["id"],
                    primary=first["id"],
                    reason="Same asset and "
                    + (value if kind == "CVE" else "normalized title"),
                )
            )
            break
    return out


def coverage(p):
    from .assessment import GROUPS

    groups = {**GROUPS}
    known = {n for tasks in groups.values() for n in tasks}
    custom = [n for n in p["checks"] if n not in known]
    if custom:
        groups["Custom items"] = custom
    out = []
    for group, names in groups.items():
        tasks = [p["checks"].get(n, {}) for n in names]
        states = Counter(t.get("state", "Pending") for t in tasks)
        missing = [
            n
            for n, t in zip(names, tasks)
            if t.get("state") == "Completed"
            and not (t.get("reference") or t.get("recordId"))
        ]
        out.append(
            dict(
                group=group,
                total=len(tasks) - states["Not applicable"],
                done=states["Completed"],
                blocked=states["Blocked"],
                excluded=states["Not applicable"],
                missing=missing,
            )
        )
    return out


def summary(rows, today=None):
    from .assessment import ACTIVE, LEVELS

    today = today or date.today()
    active = [r for r in rows if r["status"] in ACTIVE]

    def age(r):
        try:
            return max(0, (today - date.fromisoformat(r["first"][:10])).days)
        except (ValueError, KeyError, TypeError):
            return None

    owners = defaultdict(lambda: dict(active=0, high=0, late=0))
    ages = Counter()
    for r in active:
        team = owners[r.get("owner") or "Unassigned"]
        team["active"] += 1
        team["high"] += int(r["severity"] in ("High", "Critical"))
        team["late"] += int(bool(r.get("due") and r["due"] < today.isoformat()))
        days = age(r)
        ages[
            (
                "Unknown"
                if days is None
                else (
                    "0–7"
                    if days <= 7
                    else "8–30" if days <= 30 else "31–90" if days <= 90 else "91+"
                )
            )
        ] += 1
    return dict(
        active=len(active),
        late=sum(t["late"] for t in owners.values()),
        high=sum(t["high"] for t in owners.values()),
        unassigned=sum(not r.get("owner") for r in active),
        undated=sum(not r.get("due") for r in active),
        owners=[
            dict(owner=k, **v)
            for k, v in sorted(
                owners.items(),
                key=lambda item: (
                    -item[1]["late"],
                    -item[1]["high"],
                    -item[1]["active"],
                    item[0],
                ),
            )
        ],
        ages={key: ages[key] for key in ["0–7", "8–30", "31–90", "91+", "Unknown"]},
        reviews=sum(
            r["status"] == "Risk accepted"
            and bool(r.get("due") and r["due"] < today.isoformat())
            for r in rows
        ),
    )


def decision(r, code, p):
    obj = r.get("decisions", {}).get(code)
    if not obj:
        return None
    return dict(**obj, stale=obj.get("context") != context(r, code, p))


def context(r, code, p):
    return fingerprint(
        [
            r["asset"],
            r["title"],
            r["evidence"],
            r.get("reference"),
            r.get("description"),
            p["catalog"].get(code),
        ]
    )


def act(p, action, d, who):
    from .assessment import record, text, audit, now, require, change

    r = record(p, d["id"])
    require(not r.get("merged") and r["kind"] == "Finding", "Choose a current finding.")
    note = text(d["note"], 1000)
    require(len(note) >= 8, "Explain your decision in at least eight characters.")
    if action == "advisory":
        code = text(d["code"], 100)
        require(
            code in codes(r)
            and d["verdict"] in ("Applicable", "Not applicable", "Needs review"),
            "Invalid advisory decision.",
        )
        bucket = r.setdefault("decisions", {})
        entry = dict(
            verdict=d["verdict"],
            at=now(),
            actor=who,
            note=note,
            context=context(r, code, p),
        )
        audit(
            p,
            who,
            "Advisory review",
            f"VF-{r['id']} / {code}",
            bucket.get(code, {}),
            entry,
        )
        bucket[code] = entry
    elif action == "compare":
        primary = d["primary"]
        require(
            type(primary) == int
            and any(
                x["id"] == r["id"] and x["primary"] == primary
                for x in related(p["records"])
            ),
            "Refresh duplicate suggestions.",
        )
        require(type(d["merge"]) is bool, "Choose a decision.")
        if d["merge"]:
            r["possible"] = primary
            change(p, "merge", d, who)
        else:
            r.setdefault("distinct", {})[str(primary)] = note
        audit(
            p,
            who,
            "Duplicate review",
            str(r["id"]),
            {},
            dict(primary=primary, note=note, merged=d["merge"]),
        )
    return "Decision recorded"
