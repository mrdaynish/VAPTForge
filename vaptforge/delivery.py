"""Render every publication format from the same audience-specific projection."""

import base64, json, io, re
from collections import Counter
from html import escape
from . import review
from .assessment import ACTIVE, LEVELS, now, require, view, GROUPS

PROFILES = ["Client", "Executive", "Technical", "Retest", "Portfolio", "Internal"]


def coverage(p):
    tasks = [item for group in GROUPS.values() for item in group] + [
        item for item in p["checks"] if not any(item in g for g in GROUPS.values())
    ]
    states = Counter(p["checks"].get(t, {}).get("state", "Pending") for t in tasks)
    return f"{states['Completed']} completed · {states['Pending']} pending · {states['Blocked']} blocked · {states['Not applicable']} excluded"


def projection(p, profile, selection=None):
    require(profile in PROFILES, "Select an audience.")
    internal = profile == "Internal"
    public = profile == "Portfolio"
    records = [
        r
        for r in p["records"]
        if not r.get("merged")
        and r["kind"] == "Finding"
        and (selection is None or r["id"] in selection)
    ]
    if not internal:
        records = [
            r
            for r in records
            if r["status"] in ACTIVE + ["Resolved", "Risk accepted"]
            and r.get("approved") == "Yes"
        ]
    if profile == "Retest":
        records = [
            r
            for r in records
            if r["status"] in ["Resolved", "Ready for retest", "Reopened"]
        ]
    records.sort(key=lambda r: LEVELS.index(r["severity"]), reverse=True)
    require(
        records,
        "No eligible findings. Check the filter, status and publication approval.",
    )
    if public:
        # No user text, filenames, dates of observations or source identifiers.
        return dict(
            title="Anonymized assessment",
            classification="Portfolio",
            brand="VAPTForge",
            profile=profile,
            rows=[
                dict(
                    id=i + 1,
                    title="Reviewed finding " + str(i + 1),
                    asset="Asset " + str(i + 1),
                    status=r["status"],
                    severity=r["severity"],
                )
                for i, r in enumerate(records)
            ],
        )
    meta = {
        k: p.get(k, "")
        for k in "scope client assessor type start end exclusions limitations classification summary version company method audience".split()
    }
    result = dict(
        title=p["name"], profile=profile, brand=p.get("company") or "VAPTForge", **meta
    )
    result["classification"] = result["classification"] or "Confidential"
    result["coverage"] = coverage(p)
    result["priorities"] = review.summary(records)
    result["methodology"] = [
        {k: v for k, v in g.items() if k != "missing"}
        for g in review.coverage(p)
        if g["group"] != "Custom items"
    ]
    keys = "id title asset severity status impact remedy owner due score"
    if profile != "Executive":
        keys += " description category cwe reference vector rationale business proof"
    result["rows"] = []
    for r in records:
        row = dict(r) if internal else {k: r[k] for k in keys.split() if k in r}
        if profile == "Retest":
            row["outcomes"] = [
                {
                    k: event.get(k)
                    for k in ["retestDate", "status", "performed", "after"]
                }
                for event in r["history"]
                if event.get("retestDate")
            ]
        result["rows"].append(row)
    if internal:
        result["workspace"] = view(p)
    return result


def blocks(p, x, style, photos):
    public = x["profile"] == "Portfolio"
    internal = x["profile"] == "Internal"
    rows = x["rows"]
    if not public:
        for f in p["files"].values():
            if f["stage"] == "Logo":
                yield "logo", f["data"]
                break
    yield "label", x["brand"] + "   /   " + x["profile"].upper()
    yield "title", x["title"]
    yield "text", x["classification"] + "   ·   " + now()[:10]
    if not public:
        yield "head", "Document control"
        for key in (
            "client",
            "assessor",
            "version",
            "type",
            "start",
            "end",
            "audience",
        ):
            if x[key]:
                yield "text", key.title() + "   /   " + x[key]
    yield "head", "Contents"
    yield "text", "01  Summary and scope     /     02  Priority actions     /     03  Findings and outcomes"
    yield "break", ""
    yield "head", "01    Executive summary"
    if x.get("summary"):
        yield "text", x["summary"]
    outstanding = [r for r in rows if r["status"] in ACTIVE]
    yield "text", f"{len(rows)} included findings. {len(outstanding)} active. Counts refer only to this export."
    for l in reversed(LEVELS):
        n = sum(r["severity"] == l for r in outstanding)
        if n:
            yield "label", f"{l.upper()}     {n} active"
    if not public:
        s = x["priorities"]
        yield "sub", "Management decisions"
        yield "text", f"{s['high']} high or critical active • {s['late']} past due • {s['unassigned']} without an owner • {s['undated']} without a deadline."
        if s["reviews"]:
            yield "text", f"Review {s['reviews']} expired risk acceptance decisions."
        if s["unassigned"]:
            yield "text", "Assign accountable teams before the next remediation review."
        if s["late"]:
            yield "text", "Escalate missed dates and agree revised milestones with each owner."
        yield "sub", "Active work by owner"
        for team in s["owners"][:8]:
            yield "text", f"{team['owner']}  /  {team['active']} active, {team['high']} high or critical, {team['late']} overdue"
        if len(s["owners"]) > 8:
            yield "text", "Showing the eight teams with the most overdue or high-priority items."
        yield "sub", "Engagement coverage (all checks)"
        for g in x["methodology"]:
            yield "text", f"{g['group']}   /   {g['done']} of {g['total']} applicable complete, {g['blocked']} blocked"
    if public:
        yield "text", "Only severity and status are retained. Assets and findings are numbered for this document."
    else:
        for key in ("scope", "exclusions", "method", "limitations", "coverage"):
            yield "sub", key.title()
            yield "text", x[key] or "Not documented"
    yield "head", "02    Priority actions"
    if not outstanding:
        yield "text", "No active work in this selection."
    for r in outstanding:
        yield "sub", f"{r['severity']}   /   {r['title']}"
        yield "text", " · ".join(
            v for v in (r.get("owner"), r.get("due"), r.get("remedy"), r["status"]) if v
        )
    yield "break", ""
    yield "head", "03    Findings and outcomes"
    for r in rows:
        yield "label", f"VF-{r['id']:03}    /    {r['severity'].upper()}    /    {r['status']}"
        yield "sub", r["title"]
        yield "text", r["asset"]
        for key in [
            "category",
            "description",
            "proof",
            "impact",
            "business",
            "cwe",
            "reference",
            "score",
            "vector",
            "rationale",
            "remedy",
            "owner",
            "due",
            "evidence",
        ]:
            value = r.get(key)
            if value is not None and value != "":
                yield "text", (
                    "CVSS" if key == "score" else key.title()
                ) + "   /   " + str(value)
        for event in r.get("outcomes", []):
            yield "text", "Retest   /   " + " · ".join(str(a) for a in event.values())
        if internal:
            for event in r["history"]:
                yield "text", json.dumps(event, ensure_ascii=False)
        if photos and x["profile"] in ("Internal", "Technical", "Retest", "Client"):
            for f in p["files"].values():
                if f["id"] == r["id"] and f["stage"] != "Logo":
                    yield "image", f["data"]
                    yield "text", f["stage"] + " · " + f["caption"] + " · SHA-256 " + f[
                        "hash"
                    ]
    if internal:
        yield "head", "Appendix    /    Change history"
        for a in p["log"]:
            yield "text", json.dumps(a, ensure_ascii=False)


def export(p, profile, fmt, style="Indigo", photos=False, selection=None):
    require(
        review.verify(p)["ok"],
        "Integrity check failed. Review the integrity panel before exporting.",
    )
    if selection is not None:
        require(
            isinstance(selection, list) and all(type(i) == int for i in selection),
            "Invalid export selection.",
        )
        selection = set(selection)
    x = projection(p, profile, selection)
    if fmt == "json":
        return json.dumps(x, ensure_ascii=False, indent=2).encode()
    color = {"Indigo": "5944BC", "Marine": "006865", "Graphite": "263850"}.get(
        style, "5944BC"
    )
    content = blocks(p, x, style, photos)
    foot = x["classification"] + "   /   " + x["profile"] + "   /   VAPTForge"
    stream = io.BytesIO()
    if fmt == "html":
        out = [
            '<!doctype html><meta charset="utf-8"><title>Assessment</title><style>body{font:16px/1.55 system-ui;max-width:860px;margin:5% auto;padding:2rem;color:#20304b;overflow-wrap:anywhere}h1,h2,b{color:#'
            + color
            + "}p{white-space:pre-wrap}img{max-width:100%}hr{break-after:page}</style>"
        ]
        for k, t in content:
            if k == "break":
                out.append("<hr>")
            elif k in ("image", "logo"):
                out.append(
                    '<img width="'
                    + ("120" if k == "logo" else "680")
                    + '" alt="Assessment image" src="data:image/png;base64,'
                    + t
                    + '">'
                )
            else:
                tag = {
                    "head": "h2",
                    "sub": "h3",
                    "title": "h1",
                    "label": "b",
                    "text": "p",
                }[k]
                out.append(f"<{tag}>{escape(t)}</{tag}>")
        return ("\n".join(out) + escape(foot)).encode()
    if fmt == "docx":
        from docx import Document
        from docx.shared import Inches, RGBColor
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        doc = Document()
        doc.core_properties.author = x["brand"][:200]
        f = doc.sections[0].footer.paragraphs[0]
        f.add_run(foot + "    /    ")
        field = OxmlElement("w:fldSimple")
        field.set(qn("w:instr"), "PAGE")
        f._p.append(field)
        for k, t in content:
            if k == "break":
                doc.add_page_break()
            elif k in ("image", "logo"):
                doc.add_picture(
                    io.BytesIO(base64.b64decode(t)),
                    width=Inches(1 if k == "logo" else 4.7),
                )
            elif k == "text":
                doc.add_paragraph(t)
            else:
                par = doc.add_heading(
                    t, {"title": 0, "head": 1, "sub": 2, "label": 3}[k]
                )
                if par.runs:
                    par.runs[0].font.color.rgb = RGBColor.from_string(color)
        doc.save(stream)
        return stream.getvalue()
    require(fmt == "pdf", "Unsupported format.")
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Image,
        PageBreak,
        Spacer,
        CondPageBreak,
        Table,
        TableStyle,
    )
    from reportlab.platypus.tableofcontents import TableOfContents

    class Indexed(SimpleDocTemplate):
        def afterFlowable(self, f):
            if getattr(f, "indexed", False):
                key = "section" + str(self.page) + str(len(index._entries))
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(f.getPlainText(), key, 0, False)
                self.notify("TOCEntry", (0, f.getPlainText(), self.page, key))

    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4

    doc = Indexed(
        stream,
        pagesize=A4,
        topMargin=72,
        bottomMargin=52,
        leftMargin=48,
        rightMargin=48,
        title=x["title"],
        author=x["brand"],
    )

    def page(c, d):
        c.saveState()
        c.setFillColor(HexColor("#" + color))
        c.rect(0, 794, 596, 48, fill=1, stroke=0)
        c.setFont("Helvetica-Bold", 11)
        c.setFillColorRGB(1, 1, 1)
        c.drawString(48, 813, x["brand"][:58])
        c.setFillColor(HexColor("#677089"))
        c.setFont("Helvetica", 9)
        c.drawString(48, 26, foot[:80])
        c.drawRightString(545, 26, str(d.page))
        c.setFillColorRGB(0.95, 0.95, 0.97)
        c.translate(310, 420)
        c.rotate(42)
        c.setFont("Helvetica-Bold", 40)
        c.drawCentredString(0, 0, x["classification"][:18])
        c.restoreState()

    index = TableOfContents()
    index.levelStyles = [
        ParagraphStyle(
            "entry",
            fontName="Helvetica",
            fontSize=11,
            leading=20,
            textColor=HexColor("#" + color),
        )
    ]
    index.dotsMinLevel = 0
    flow = [Spacer(1, 48)]
    cover = True
    ink = HexColor("#" + color)
    for_labels = {
        "Cwe": "CWE / OWASP",
        "Score": "CVSS",
        "Proof": "Evidence summary",
        "Business": "Business risk",
        "Remedy": "Recommendation",
        "Due": "Review by",
        "Vector": "CVSS vector",
    }
    for k, t in content:
        if k == "sub" and t == "Management decisions":
            s = x["priorities"]
            table = Table(
                [
                    ["HIGH / CRITICAL", "OVERDUE", "NO OWNER", "NO DEADLINE"],
                    [str(s[k]) for k in ("high", "late", "unassigned", "undated")],
                ],
                colWidths=[120] * 4,
                rowHeights=[22, 30],
            )
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), ink),
                        ("BACKGROUND", (0, 1), (-1, 1), HexColor("#EEF2FA")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
                        ("TEXTCOLOR", (0, 1), (-1, 1), ink),
                        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 9),
                        ("FONTSIZE", (0, 1), (-1, 1), 16),
                    ]
                )
            )
            flow.extend([CondPageBreak(90), Spacer(1, 10), table])
        if k == "break":
            cover = False
            flow.append(PageBreak())
            continue
        if k == "text" and t.startswith("01  Summary and scope"):
            flow.append(index)
            continue
        if k == "head" and t == "Document control":
            risk = sum(r["status"] in ACTIVE for r in x["rows"])
            box = Table(
                [
                    ["INCLUDED", "ACTIVE", "RESOLVED"],
                    [
                        str(len(x["rows"])),
                        str(risk),
                        str(sum(r["status"] == "Resolved" for r in x["rows"])),
                    ],
                ],
                colWidths=[161] * 3,
                rowHeights=[23, 35],
            )
            box.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#F0F2F9")),
                        ("TEXTCOLOR", (0, 0), (-1, -1), ink),
                        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("FONTSIZE", (0, 0), (-1, 0), 9),
                        ("FONTSIZE", (0, 1), (-1, 1), 20),
                        ("LEFTPADDING", (0, 0), (-1, -1), 14),
                    ]
                )
            )
            flow.extend([Spacer(1, 15), box, Spacer(1, 15)])
        if k == "label" and t.startswith("VF-"):
            flow.append(CondPageBreak(247))
        if (
            k == "label"
            and t.endswith(" active")
            and t.split()[0] in [v.upper() for v in LEVELS]
        ):
            name, num, _ = t.split()
            scale = 360 * int(num) / max(len(x["rows"]), 1)
            b = Table(
                [[name + "  " + num, "", ""]],
                colWidths=[115, scale, 361 - scale],
                rowHeights=[14],
            )
            b.setStyle(
                TableStyle(
                    [
                        ("FONTNAME", (0, 0), (0, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (0, 0), 8),
                        ("TEXTCOLOR", (0, 0), (0, 0), ink),
                        ("BACKGROUND", (1, 0), (1, 0), ink),
                        ("BACKGROUND", (2, 0), (2, 0), HexColor("#eff0fa")),
                    ]
                )
            )
            flow.extend([b, Spacer(1, 5)])
            continue
        if k in ("logo", "image"):
            im = Image(io.BytesIO(base64.b64decode(t)))
            im._restrictSize(95, 72) if k == "logo" else im._restrictSize(470, 335)
            im.hAlign = "LEFT"
            flow.append(im)
            continue
        size = {"title": 30, "head": 18, "sub": 13, "label": 10, "text": 10}[k]
        st = ParagraphStyle(
            k,
            fontName="Helvetica" if k == "text" else "Helvetica-Bold",
            fontSize=size,
            leading=size * 1.36,
            textColor=HexColor("#" + ("243754" if k in ("text", "sub") else color)),
            spaceBefore=10 if k != "text" else 0,
            spaceAfter=8,
        )
        markup = escape(t).replace("\n", "<br/>")
        if k == "text" and "   /   " in t and len(t.split("   /   ")[0]) < 25:
            prefix, body = t.split("   /   ", 1)
            markup = (
                "<b>"
                + escape(for_labels.get(prefix, prefix))
                + "</b> &nbsp; "
                + escape(body).replace("\n", "<br/>")
            )
        el = Paragraph(markup, st)
        if k == "head" and not cover:
            el.indexed = True
        if k in ("head", "sub", "label") and len(t) < 170:
            el.keepWithNext = True
        flow.append(el)
    doc.multiBuild(flow, onFirstPage=page, onLaterPages=page)
    return stream.getvalue()
