"""Local v5 service. The old SQLite API is never mounted here."""

import asyncio, base64, copy, json, secrets, sqlite3, time, webbrowser
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Timer
from fastapi import FastAPI, Request
from fastapi.responses import Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from . import assessment as a, review
from .delivery import export
from .vault import Vault, MAX, seal, unseal, derive, check_new


def application(path, browser_url=None):
    legacy = Path(path).with_suffix(".sqlite3")
    v = Vault(Path(path).with_suffix(".vf4"))

    failures = {}

    @asynccontextmanager
    async def lifespan(app):
        async def expire():
            while True:
                await asyncio.sleep(10)
                v.expire()

        timer = asyncio.create_task(expire())
        if browser_url:
            Timer(0.8, webbrowser.open, args=(browser_url,)).start()
        try:
            yield
        finally:
            timer.cancel()
            v.lock()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def guard(req, call):
        origin = req.headers.get("origin")
        if req.method != "GET" and (
            req.headers.get("X-Forge") != "local"
            or (origin and origin != "http://" + req.headers.get("host", ""))
        ):
            return Response(status_code=403)
        res = await call(req)
        res.headers.update(
            {
                "X-Frame-Options": "DENY",
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
            }
        )
        return res

    @app.get("/api/health")
    def health():
        return {
            "ok": True,
            "version": "5.0.0",
            "database": "sealed" if v.path.exists() else "uninitialized",
        }

    @app.get("/api/status")
    def status():
        return {
            "exists": v.path.exists(),
            "legacy": legacy.exists(),
            "recovery": v.recovery_enabled(),
        }

    @app.post("/api/{action}")
    async def api(action: str, req: Request):
        throttle = None
        try:
            body = bytearray()
            async for part in req.stream():
                body.extend(part)
                a.require(
                    len(body) < (90000000 if action == "restore" else 7500000),
                    "Upload exceeds size limit.",
                )
            d = json.loads(body)
            a.require(isinstance(d, dict), "Invalid request.")
            v.expire()
            if action in ("unlock", "recover", "restore", "change", "issue", "revoke"):
                throttle = action
                stamp = time.monotonic()
                failures[action] = [
                    t for t in failures.get(action, []) if t > stamp - 60
                ]
                if len(failures[action]) >= 5:
                    delay = max(1, int(failures[action][0] + 61 - stamp))
                    return JSONResponse(
                        {
                            "detail": f"Too many failed attempts. Retry in {delay} seconds."
                        },
                        429,
                        headers={"Retry-After": str(delay)},
                    )
            if action == "recover":
                a.require(d["password"] == d["confirm"], "Passphrases do not match.")
                a.require(isinstance(d.get("recovery"), str), "Enter the recovery key.")
                v.replace_secret(d["password"], recovery=d["recovery"])
                failures.clear()
                return {}
            if action in ("unlock", "initialize", "restore"):
                if action != "unlock":
                    a.require(
                        d["password"] == d["confirm"], "Passphrases do not match."
                    )
                v.open(
                    d["password"],
                    action != "unlock",
                    legacy if d.get("legacy") and legacy.is_file() else None,
                    a.decode(d["data"], MAX + 48) if action == "restore" else None,
                )
                failures.clear()
                return dict(
                    token=v.token,
                    flow=a.FLOW,
                    levels=a.LEVELS,
                    active=a.ACTIVE,
                    groups=a.GROUPS,
                    templates=a.templates(),
                )
            if not v.token or not secrets.compare_digest(
                v.token, req.headers.get("X-Session", "")
            ):
                return JSONResponse({"detail": "Locked. Sign in again."}, 401)
            if action == "lock":
                v.lock()
                return {}
            v.touch()
            if action == "ping":
                return {}
            if action == "score":
                return {"score": a.score(a.text(d["vector"], 500))}
            data = v.data
            name = d.get("project")
            projects = data["projects"]
            current = projects.get(name)
            if action == "read":
                if not current:
                    current = next(
                        (p for p in projects.values() if not p["archived"]), None
                    )
                return dict(
                    recovery=v.recovery_enabled(),
                    minutes=data["minutes"],
                    revision=data["revision"],
                    projects=[
                        dict(name=p["name"], archived=p["archived"])
                        for p in projects.values()
                    ],
                    workspace=a.view(current) if current else None,
                )
            a.require(
                d["revision"] == data["revision"],
                "Data changed. Refresh before continuing.",
            )
            if action == "issue":
                result = v.issue(d["current"])
                failures.pop(action, None)
                return {"secret": result}
            if action == "change":
                a.require(d["password"] == d["confirm"], "Passphrases do not match.")
                v.replace_secret(d["password"], current=d["current"])
                failures.clear()
                return {}
            if action == "backup":
                check_new(d["password"])
                salt = secrets.token_bytes(16)
                a.require(
                    d["password"] == d["confirm"], "Backup passphrases do not match."
                )
                raw = seal(data, derive(d["password"], salt), salt)
                return Response(raw, media_type="application/octet-stream")
            if action == "verify":
                a.require(current is not None, "Select a workspace.")
                return review.manifest(current, data["revision"])
            if action == "revoke":
                v.revoke(d["current"])
                failures.pop(action, None)
                return {"message": "Recovery disabled", "project": name}
            if action == "export":
                return Response(
                    export(
                        current,
                        d["profile"],
                        d["format"],
                        d["style"],
                        d.get("images") is True,
                        d.get("selection"),
                    ),
                    media_type="application/octet-stream",
                )
            if action == "image":
                f = current["files"][d["file"]]
                raw = base64.b64decode(f["data"])
                a.require(a.digest(raw) == f["hash"], "Integrity check failed.")
                return Response(raw, media_type="image/png")
            # Only the selected engagement can be mutated in a transaction.
            ps = projects.copy()
            working = {**data, "projects": ps}
            if current and action not in ("settings", "create", "delete"):
                ps[name] = copy.deepcopy(current)
            message = "Saved"
            who = a.text(d.get("actor", ""), 120)
            a.require(who, "Enter your reviewer name.")
            if action == "create":
                name = a.text(d["name"], 100)
                a.require(name not in ps, "Name already in use.")
                p = ps[name] = a.project(name, a.text(d["scope"]))
                a.change(p, "profile", d, who)
                a.audit(p, who, "Created engagement", name, {}, dict(scope=p["scope"]))
            elif action == "delete":
                a.require(
                    ps[name]["archived"] and d["confirm"] == name,
                    "Archive first and enter the exact workspace name.",
                )
                del ps[name]
                name = None
                message = "Workspace removed from this vault"
            elif action == "settings":
                a.require(d["minutes"] in (5, 15, 30, 60), "Invalid timeout.")
                working["minutes"] = d["minutes"]
            else:
                a.require(
                    action == "archive" or not ps[name]["archived"],
                    "Restore this workspace first.",
                )
                message = a.change(ps[name], action, d, who)
                if ps[name]["archived"]:
                    name = None
            v.commit(working)
            v.touch()
            return dict(project=name, message=message)
        except (
            KeyError,
            TypeError,
            AttributeError,
            IndexError,
            RecursionError,
            UnicodeError,
        ):
            return JSONResponse(
                {"detail": "Check the selected file, workspace and required fields."},
                400,
            )
        except ValueError as exc:
            if throttle:
                failures[throttle].append(time.monotonic())
            return JSONResponse({"detail": str(exc)[:260]}, 400)
        except (OSError, sqlite3.DatabaseError):
            return JSONResponse(
                {
                    "detail": "Could not read or save local data. Check storage and file permissions."
                },
                409,
            )

    app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True))
    return app
