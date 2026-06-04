"""FastAPI app for roundup: manage sources, refresh feeds, browse items, build
digests.

API-only under /api; the built React frontend (frontend/dist) is served at /,
with a no-build fallback. No auth — roundup is a personal, local tool.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from notifykit import Notifier, WebhookChannel
from pydantic import BaseModel

from . import config, fetcher
from .digest import build_notification
from .models import Source
from .store import Store

store = Store(config.DB_PATH)

app = FastAPI(title="roundup", description="Aggregate RSS/JSON sources and build digests.")

# --- security headers ----------------------------------------------------
_CSP = (
    "default-src 'self'; script-src 'self'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; "
    "connect-src 'self'; base-uri 'self'; frame-ancestors 'none'"
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Content-Security-Policy", _CSP)
    response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


# --- schemas -------------------------------------------------------------
class SourceIn(BaseModel):
    name: str
    url: str
    kind: str = "rss"
    config: dict = {}


class SourceOut(BaseModel):
    name: str
    url: str
    kind: str


class ItemOut(BaseModel):
    source: str
    title: str
    url: str
    summary: str
    published: str
    guid: str


class DigestIn(BaseModel):
    limit: int = 20
    webhook: str | None = None


class DigestOut(BaseModel):
    title: str
    body: str
    count: int


# --- routes --------------------------------------------------------------
@app.get("/api/status")
def status() -> dict:
    return {"sources": len(store.sources()), "items": store.item_count()}


@app.get("/api/sources", response_model=list[SourceOut])
def sources() -> list[SourceOut]:
    return [SourceOut(name=s.name, url=s.url, kind=s.kind) for s in store.sources()]


@app.post("/api/sources", response_model=SourceOut, status_code=201)
def add_source(body: SourceIn) -> SourceOut:
    if not body.name.strip() or not body.url.strip():
        raise HTTPException(400, "Name and URL are required.")
    if body.kind not in ("rss", "json"):
        raise HTTPException(400, "kind must be 'rss' or 'json'.")
    store.add_source(Source(name=body.name.strip(), url=body.url.strip(),
                            kind=body.kind, config=body.config))
    return SourceOut(name=body.name.strip(), url=body.url.strip(), kind=body.kind)


@app.delete("/api/sources/{name}", status_code=204)
def delete_source(name: str) -> None:
    if not store.delete_source(name):
        raise HTTPException(404, "No such source.")


@app.post("/api/refresh")
def refresh_all() -> dict[str, int]:
    return fetcher.refresh_all(store)


@app.post("/api/refresh/{name}")
def refresh_one(name: str) -> dict:
    source = store.get_source(name)
    if source is None:
        raise HTTPException(404, "No such source.")
    client = fetcher.build_client()
    try:
        new = store.add_items(name, fetcher.fetch_source(source, client=client))
    finally:
        client.close()
    return {"source": name, "new": new}


@app.get("/api/items", response_model=list[ItemOut])
def items(limit: int = 30, source: str | None = None) -> list[ItemOut]:
    return [
        ItemOut(source=i.source, title=i.title, url=i.url, summary=i.summary,
                published=i.published, guid=i.guid)
        for i in store.recent(limit, source=source)
    ]


@app.post("/api/digest", response_model=DigestOut)
def digest(body: DigestIn) -> DigestOut:
    rows = store.recent(body.limit)
    note = build_notification(rows)
    if body.webhook:
        Notifier(WebhookChannel(body.webhook)).send(note)
    return DigestOut(title=note.title, body=note.body, count=len(rows))


# --- UI ------------------------------------------------------------------
_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
else:
    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(
            "<h1>roundup</h1><p>Build the frontend: "
            "<code>cd frontend &amp;&amp; npm install &amp;&amp; npm run build</code>, "
            "or run <code>python dev.py</code>.</p>"
        )
