"""Read completed reports as inert data. Keep the original column values."""
import csv
import io
import json
from html.parser import HTMLParser

SCHEMAS = {
    "AccessMatrix": "Actor Owner Action Method HTTP Expected Observed Verdict".split(),
    "ReconDiff": "Host TCP Baseline Retest Assessment".split(),
    "AdvisoryCheck": "Package Version Advisory Decision Reason Source".split(),
}


class Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            if self.row is not None:
                raise ValueError("Nested table row")
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append("".join(self.cell))
            self.cell = None
        if tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def parse(data, suffix):
    from .plugins import READERS
    if suffix in READERS:
        yield from READERS[suffix](data)
        return
    text = data.decode("utf-8-sig")
    if suffix == ".json":
        items = json.loads(text)
        if not isinstance(items, list) or not items:
            raise ValueError("Expected a nonempty JSON array")
        for item in items:
            if not isinstance(item, dict) or set(item) != {"title", "asset", "evidence"}:
                raise ValueError("Each JSON row requires title, asset and evidence")
            validate(item.values())
            yield "Manual", item["title"], item["asset"], item
        return
    if suffix == ".csv":
        rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    elif suffix in (".html", ".htm"):
        table = Table()
        table.feed(text)
        table.close()
        if table.row is not None:
            raise ValueError("Incomplete HTML table")
        rows = table.rows
    else:
        raise ValueError("Use a supported HTML, CSV or JSON report")
    if len(rows) < 2:
        raise ValueError("Missing header or observations")
    source = next((key for key, header in SCHEMAS.items() if header == rows[0]), None)
    if not source:
        raise ValueError("Unknown report header. Keep the original Access Matrix, AdvisoryCheck or ReconDiff columns.")
    for row in rows[1:]:
        validate(row)
        item = dict(zip(rows[0], row, strict=True))
        if source == "AccessMatrix":
            title = f"{item['Action']} · {item['Verdict']}"
            asset = f"{item['Actor']} / {item['Owner']}"
        elif source == "ReconDiff":
            title = item["Assessment"]
            asset = f"{item['Host']} · TCP {item['TCP']}"
        else:
            title = f"{item['Advisory']} · {item['Decision']}"
            asset = f"{item['Package']} {item['Version']}"
        yield source, title, asset, item


def validate(values):
    if any(not isinstance(v, str) or not v.strip() or len(v) > 4000 for v in values):
        raise ValueError("Fields must contain 1 to 4000 characters")
