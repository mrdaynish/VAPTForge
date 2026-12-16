"""Build a self-contained, searchable snapshot from escaped evidence."""
from html import escape
from pathlib import Path


def card(item):
    evidence = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>"
                       for k, v in item["evidence"].items())
    for key, value in item.get("task", {}).items():
        if key != "record" and value:
            evidence += f"<dt>{escape(key.title())}</dt><dd>{escape(value)}</dd>"
    for entry in item.get("advisories", []):
        details = " · ".join(str(v) for k, v in entry.items() if k != "project" and v is not None)
        evidence += f"<dt>Advisory</dt><dd>{escape(details)}</dd>"
    events = "".join(f"<li>{escape(e['created'])} UTC · {escape(e['status'])} · "
                     f"{escape(e['severity'])}<br>{escape(e['note'])}</li>" for e in item["history"])
    row = {k: escape(str(v)) for k, v in item.items() if k not in ("history", "evidence")}
    return f"""<details data-state="{row['status']}" data-source="{row['source']}">
    <summary><span class="num">#{item['id']:03}</span><span><b>{row['title']}</b>
    <small>{row['asset']}</small></span><span>{row['source']}</span>
    <span>{row['severity'].capitalize()}</span><span><em>{row['status'].capitalize()}</em></span></summary>
    <article><h3>Evidence</h3><dl>{evidence}</dl>
    <h3>Review history</h3><ol>{events or '<li>Awaiting review</li>'}</ol>
    <small>{row['filename']} · Imported {row['created']} UTC · SHA-256 {row['digest']}</small></article></details>"""


def render(data):
    rows = data["records"]
    template = Path(__file__).with_name("report.html").read_text(encoding="utf-8")
    metrics = [("Observations", len(rows))] + [
        (label, sum(r["status"] == state for r in rows)) for state, label in
        (("open", "Awaiting review"), ("confirmed", "Confirmed"), ("resolved", "Resolved"))]
    sections = {
        "project": escape(data["project"]), "scope": escape(data["scope"]),
        "cards": "".join(map(card, rows)),
        "metrics": "".join(f"<div>{label}<strong>{count}</strong></div>" for label, count in metrics),
        "sources": "".join(f"<option>{escape(name)}</option>" for name in sorted({r["source"] for r in rows}))
    }
    from string import Template
    return Template(template).substitute(sections)
