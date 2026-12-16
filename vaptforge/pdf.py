"""Portable PDF export for a single workspace."""
from collections import Counter
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak


def make_pdf(data):
    stream = BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=A4, leftMargin=45, rightMargin=45,
                            topMargin=65, bottomMargin=50, title="VAPTForge assessment")
    flow = []

    def line(value, size=10, bold=False, color="#20364b"):
        style = ParagraphStyle("line", fontName="Helvetica-Bold" if bold else "Helvetica",
                               fontSize=size, leading=size * 1.35, textColor=colors.HexColor(color),
                               spaceAfter=6, keepWithNext=bold and len(str(value)) < 150)
        flow.append(Paragraph(escape(str(value)).replace("\n", "<br/>"), style))

    def page(canvas, document):
        canvas.setFillColor(colors.HexColor("#142b42"))
        canvas.rect(0, 796, 596, 46, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 11)
        canvas.drawString(45, 813, "VAPTForge     /     ASSESSMENT REPORT")
        canvas.setFillColor(colors.HexColor("#557088"))
        canvas.drawString(45, 25, "Private   /   Review before sharing")
        canvas.drawRightString(550, 25, str(document.page))

    rows = data["records"]
    line(data["project"], 24, True)
    line(data["scope"], 12)
    line("Executive summary", 16, True)
    stats = Counter(row["status"] for row in rows)
    line(f"{len(rows)} observations reviewed or awaiting review.")
    for state in ("open", "confirmed", "retest", "resolved", "dismissed"):
        line(f"{state.title()}  /  {stats[state]}")
    line("Method and limitations", 14, True)
    line("This snapshot consolidates supplied reports and reviewer decisions. Severity is assigned during review. Catalog matches use explicit identifiers and require verification.")
    line("Catalog  /  " + (data["catalog"]["version"] or "No snapshot loaded"))
    line("Outstanding work", 14, True)
    for row in rows:
        if row["status"] in ("confirmed", "retest"):
            line(f"#{row['id']}   {row['severity'].upper()}   {row['title']}   /   {row['asset']}")
    if not stats["confirmed"] and not stats["retest"]:
        line("No confirmed items or pending retests.")
    if rows:
        flow.append(PageBreak())
    for row in rows:
        line(f"#{row['id']}   {row['title']}", 14, True, "#05665e")
        line(f"{row['asset']}   /   {row['severity'].upper()}   /   {row['status'].upper()}")
        line(f"{row['source']}   /   {row['filename']}   /   {row['created']} UTC", 9)
        for key, value in row["evidence"].items():
            if value:
                line(f"{key}  /  {value}")
        for adv in row["advisories"]:
            line(f"{adv['code']}   {adv.get('title', 'No local match')}   CVSS {adv.get('score') if adv.get('score') is not None else 'unavailable'}")
            if adv.get("action"):
                line(adv["action"])
        for key, value in row.get("task", {}).items():
            if value and key != "record":
                line(f"{key.title()}  /  {value}")
        for e in row["history"]:
            line(f"{e['created']} UTC   {e['status']} ({e['severity']})   /   {e['note']}", 9)
        flow.append(Spacer(1, 14))
    doc.build(flow, onFirstPage=page, onLaterPages=page)
    return stream.getvalue()
