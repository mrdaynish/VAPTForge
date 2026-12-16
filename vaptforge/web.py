"""Single-user dashboard. Only accept local browser requests."""
import csv
import tempfile
import json
import os
import sqlite3
import webbrowser
from contextlib import closing, asynccontextmanager
from datetime import date
from pathlib import Path
from threading import Timer
from urllib.parse import urlsplit

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import store
from .intelligence import load_catalog
from .pdf import make_pdf
from .report import render


class Project(BaseModel):
    name: str
    scope: str


class Review(BaseModel):
    status: str
    severity: str
    note: str
    revision: int
    owner: str = Field("", max_length=120)
    due: str = ""
    remedy: str = Field("", max_length=4000)


def application(path, browser_url=None):
    @asynccontextmanager
    async def lifespan(app):
        with closing(store.connect(path)):
            pass
        if browser_url:
            Timer(0.6, webbrowser.open, args=(browser_url,)).start()
        yield

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def guard(request: Request, call_next):
        origin = request.headers.get("origin")
        if request.method != "GET" and (request.headers.get("x-forge") != "local" or
                (origin and urlsplit(origin).netloc != request.headers.get("host"))):
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    def invalid(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=400)

    for problem in (ValueError, sqlite3.IntegrityError, csv.Error, RecursionError):
        app.add_exception_handler(problem, invalid)

    @app.exception_handler(sqlite3.DatabaseError)
    def database_error(request, exc):
        return JSONResponse({"ok": False, "detail": "Database unavailable. Check storage, permissions and the last backup."}, status_code=503)

    @app.get("/api/health")
    def health():
        # Opening an existing file in rw mode avoids creating a replacement after data loss.
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=2)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                for table in ("projects", "archived", "records", "history", "tasks", "imports", "catalog"):
                    db.execute(f"SELECT 1 FROM {table} LIMIT 1")
                if db.execute("PRAGMA quick_check(1)").fetchone()[0] != "ok":
                    raise sqlite3.DatabaseError("Integrity check failed")
                if db.execute("PRAGMA foreign_key_check").fetchone():
                    raise sqlite3.DatabaseError("Inconsistent references")
            finally:
                db.rollback()
        return {"ok": True, "database": "ready"}

    @app.get("/api/projects")
    def projects():
        with closing(store.connect(path)) as db:
            return [dict(r) for r in db.execute("SELECT name,scope FROM projects WHERE name NOT IN (SELECT project FROM archived) ORDER BY rowid")]

    @app.get("/api/archived")
    def archived():
        with closing(store.connect(path)) as db:
            return [r[0] for r in db.execute("SELECT project FROM archived ORDER BY project")]

    @app.post("/api/archive")
    def archive(project: str, hide: bool):
        with closing(store.connect(path)) as db, db:
            store.scope_of(db, project)
            if hide:
                db.execute("INSERT OR IGNORE INTO archived VALUES (?)", (project,))
            else:
                db.execute("DELETE FROM archived WHERE project=?", (project,))
        return {"message": "Workspace archived" if hide else "Workspace restored"}

    @app.get("/api/backup")
    def backup():
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "forge.sqlite3"
            with closing(store.connect(path)) as db, closing(sqlite3.connect(target)) as copy:
                db.backup(copy)
            return Response(target.read_bytes(), media_type="application/octet-stream", headers={
                "Content-Disposition": 'attachment; filename="forge-backup.sqlite3"'})

    @app.post("/api/projects")
    def create(body: Project):
        with closing(store.connect(path)) as db:
            try:
                store.create(db, body.name.strip(), body.scope.strip())
            except sqlite3.IntegrityError as exc:
                raise ValueError("Name already used. Check archived workspaces or choose another name.") from exc
            return {"message": "Workspace created"}

    @app.get("/api/workspace")
    def read(project: str, export: str = ""):
        with closing(store.connect(path)) as db:
            data = store.snapshot(db, project)
        if not export:
            return data
        if export == "pdf":
            content, mime = make_pdf(data), "application/pdf"
        elif export == "html":
            content, mime = render(data), "text/html"
        elif export == "json":
            content, mime = json.dumps(data, indent=2), "application/json"
        else:
            raise ValueError("Unsupported export")
        return Response(content, media_type=mime, headers={
            "Content-Disposition": f'attachment; filename="assessment.{export}"'})

    @app.post("/api/import")
    async def upload(request: Request, project: str, filename: str, catalog: bool = False):
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > 5_000_000:
                raise ValueError("Upload limit is 5 MB")
            data.extend(chunk)
        with closing(store.connect(path)) as db:
            store.scope_of(db, project)
            if catalog:
                count = load_catalog(db, project, data)
                return {"message": f"Loaded {count} catalog entries"}
            count = store.ingest_bytes(db, project, filename, data)
            return {"message": f"Imported {count} observations" if count else "Already imported"}

    @app.post("/api/review")
    def update(project: str, number: int, body: Review):
        if not body.severity.strip():
            raise ValueError("Choose a severity or unrated")
        if body.due:
            date.fromisoformat(body.due)
        with closing(store.connect(path)) as db:
            store.review(db, project, number, body.status, body.severity, body.note,
                         task=body, revision=body.revision)
            return {"message": "Review saved"}

    app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True))
    return app


def serve(path, port, launch):
    from .studio import application
    url = f"http://127.0.0.1:{port}" if launch else None
    host = "0.0.0.0" if os.getenv("FORGE_CONTAINER") == "1" else "127.0.0.1"
    uvicorn.run(application(path, url), host=host, port=port, access_log=False)
