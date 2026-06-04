"""API tests for the roundup FastAPI app (feeds mocked via apikit MockTransport)."""

from __future__ import annotations

import httpx
import pytest
from apikit import NO_RETRIES, ApiClient
from fastapi.testclient import TestClient

from roundup import fetcher
from roundup.app import app, store

RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel><title>F</title>
  <item><title>First</title><link>http://e/1</link><guid>g1</guid></item>
  <item><title>Second</title><link>http://e/2</link><guid>g2</guid></item>
</channel></rss>"""


@pytest.fixture
def client():
    for s in store.sources():
        store.delete_source(s.name)
    return TestClient(app)


def mock_client() -> ApiClient:
    def handler(_req):
        return httpx.Response(200, text=RSS)
    return ApiClient(client=httpx.Client(transport=httpx.MockTransport(handler)), retry=NO_RETRIES)


def test_status_empty(client):
    assert client.get("/api/status").json() == {"sources": 0, "items": 0}


def test_source_crud(client):
    r = client.post("/api/sources", json={"name": "feed", "url": "http://e/rss", "kind": "rss"})
    assert r.status_code == 201
    assert [s["name"] for s in client.get("/api/sources").json()] == ["feed"]
    assert client.delete("/api/sources/feed").status_code == 204
    assert client.get("/api/sources").json() == []


def test_add_source_validation(client):
    assert client.post("/api/sources", json={"name": "", "url": "x"}).status_code == 400
    assert client.post("/api/sources", json={"name": "a", "url": "u", "kind": "xml"}).status_code == 400


def test_delete_unknown_source_404(client):
    assert client.delete("/api/sources/nope").status_code == 404


def test_refresh_and_items(client, monkeypatch):
    client.post("/api/sources", json={"name": "feed", "url": "http://e/rss", "kind": "rss"})
    monkeypatch.setattr(fetcher, "build_client", lambda *a, **k: mock_client())

    assert client.post("/api/refresh").json() == {"feed": 2}
    items = client.get("/api/items").json()
    assert {i["title"] for i in items} == {"First", "Second"}
    # already seen -> nothing new on a second refresh
    assert client.post("/api/refresh/feed").json() == {"source": "feed", "new": 0}


def test_digest(client, monkeypatch):
    client.post("/api/sources", json={"name": "feed", "url": "http://e/rss", "kind": "rss"})
    monkeypatch.setattr(fetcher, "build_client", lambda *a, **k: mock_client())
    client.post("/api/refresh")

    d = client.post("/api/digest", json={"limit": 10}).json()
    assert d["count"] == 2 and "First" in d["body"]


def test_index_served(client):
    assert client.get("/").status_code == 200


def test_health_and_security_headers(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
