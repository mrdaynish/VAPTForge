"""Local assessment workspace and evidence review CLI."""
import argparse
import csv
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from . import store
from . import __version__
from .report import render


def parser():
    app = argparse.ArgumentParser(prog="vaptforge", description=__doc__)
    app.add_argument("--version",action="version",version="VAPTForge "+__version__)
    app.add_argument("--db", type=Path, default=Path("private/forge.sqlite3"))
    commands = app.add_subparsers(dest="command", required=True)
    server = commands.add_parser("serve", help="Run local web dashboard")
    server.add_argument("--port", default=8765, type=int)
    server.add_argument("--open", action="store_true")
    commands.add_parser("projects", help="List workspaces")
    new = commands.add_parser("create", help="Create a workspace")
    new.add_argument("project")
    new.add_argument("--scope", required=True)
    ingest = commands.add_parser("import", help="Add one saved report")
    ingest.add_argument("project")
    ingest.add_argument("file", type=Path)
    listing = commands.add_parser("list", help="Show observation IDs")
    listing.add_argument("project")
    listing.add_argument("--status", choices=store.STATES)
    show = commands.add_parser("show", help="Read full evidence and notes")
    show.add_argument("project")
    show.add_argument("id", type=int)
    change = commands.add_parser("review", help="Record a decision")
    change.add_argument("project")
    change.add_argument("id", type=int)
    change.add_argument("status", choices=store.STATES)
    change.add_argument("--severity", choices=store.SEVERITIES)
    change.add_argument("--note", required=True)
    export = commands.add_parser("export", help="Write a new .html, .pdf or .json snapshot")
    export.add_argument("project")
    export.add_argument("output", type=Path)
    return app


def save(data, path):
    if path.suffix.lower() == ".pdf":
        from .pdf import make_pdf
        path.parent.mkdir(parents=True, exist_ok=True)
        content = make_pdf(data)
        with path.open("xb") as stream:
            stream.write(content)
        print("Saved", path.resolve())
        return
    if path.suffix.lower() == ".html":
        content = render(data)
    elif path.suffix.lower() == ".json":
        content = json.dumps(data, indent=2, ensure_ascii=False)
    else:
        raise ValueError("Choose a .html, .pdf or .json output")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(content)
    print("Saved", path.resolve())


def run(db, args):
    if args.command == "projects":
        for row in db.execute("SELECT name, scope FROM projects ORDER BY name"):
            print(*row, sep=" | ")
        return
    project = args.project
    if args.command == "create":
        store.create(db, project, args.scope)
        print("Created", project)
    elif args.command == "import":
        count = store.ingest(db, project, args.file)
        print(f"Imported {count} observations" if count else "Already imported. No changes.")
    elif args.command == "review":
        store.review(db, project, args.id, args.status, args.severity, args.note)
        print("Recorded", args.id, args.status)
    elif args.command == "export":
        save(store.snapshot(db, project), args.output)
    else:
        for item in store.snapshot(db, project)["records"]:
            if args.command == "show":
                if item["id"] == args.id:
                    print(json.dumps(item, ensure_ascii=False, indent=2))
                    return
            elif not args.status or item["status"] == args.status:
                print(*(item[key] for key in ("id", "status", "severity", "source", "title", "asset")), sep=" | ")
        if args.command == "show":
            raise ValueError("Unknown observation")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    app = parser()
    args = app.parse_args()
    try:
        if args.command == "serve":
            from .web import serve
            return serve(args.db, args.port, args.open)
        if args.db.suffix.lower()==".vf4":
            app.error("Encrypted vaults are managed by the dashboard. Use serve.")
        print("Legacy CLI uses unencrypted v3 SQLite data only.",file=sys.stderr)
        with closing(store.connect(args.db)) as db:
            run(db, args)
    except (OSError, ValueError, sqlite3.Error, csv.Error, RecursionError) as exc:
        app.error(str(exc))


if __name__ == "__main__":
    main()
