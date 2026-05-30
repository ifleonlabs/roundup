"""Offline tests for roundup — feeds are served by apikit's MockTransport."""

from __future__ import annotations

import httpx
from apikit import NO_RETRIES, ApiClient
from notifykit import MemoryChannel, Notifier

from roundup import Source, Store, fetch_source, parse_json, parse_rss, refresh_all
from roundup.digest import build_notification, send_digest

RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel>
  <title>Feed</title>
  <item><title>First</title><link>http://e/1</link><guid>g1</guid>
        <description>one</description><pubDate>Mon, 01 Jan 2024</pubDate></item>
  <item><title>Second</title><link>http://e/2</link><guid>g2</guid></item>
</channel></rss>"""

ATOM = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry><title>A</title><link href="http://a/1"/><id>id1</id><summary>s</summary></entry>
</feed>"""

JSON_BODY = {"results": [
    {"title": "T1", "url": "http://j/1", "summary": "s1"},
    {"title": "T2", "url": "http://j/2"},
]}


def mock_client(routes: dict) -> ApiClient:
    """An apikit client whose responses are chosen by URL substring."""
    def handler(request):
        url = str(request.url)
        for key, (status, body) in routes.items():
            if key in url:
                if isinstance(body, (dict, list)):
                    return httpx.Response(status, json=body)
                return httpx.Response(status, text=body)
        return httpx.Response(404)

    return ApiClient(client=httpx.Client(transport=httpx.MockTransport(handler)),
                     retry=NO_RETRIES)


# --- parsers -------------------------------------------------------------
def test_parse_rss():
    items = parse_rss(RSS)
    assert [i.guid for i in items] == ["g1", "g2"]
    assert items[0].title == "First" and items[0].url == "http://e/1"


def test_parse_atom_uses_href_and_id():
    items = parse_rss(ATOM)
    assert len(items) == 1
    assert items[0].url == "http://a/1" and items[0].guid == "id1"


def test_parse_rss_empty():
    assert parse_rss("") == []


def test_parse_json_with_config():
    items = parse_json(JSON_BODY, {"items_key": "results"})
    assert [i.title for i in items] == ["T1", "T2"]
    assert items[0].guid == "http://j/1"   # falls back to url as the id


# --- store ---------------------------------------------------------------
def test_source_roundtrip(tmp_path):
    store = Store(tmp_path / "r.db")
    store.add_source(Source("hn", "http://x/rss", "rss"))
    got = store.get_source("hn")
    assert got.url == "http://x/rss" and got.kind == "rss"
    assert [s.name for s in store.sources()] == ["hn"]


def test_add_items_dedupes(tmp_path):
    store = Store(tmp_path / "r.db")
    items = parse_rss(RSS)
    assert store.add_items("feed", items) == 2
    assert store.add_items("feed", items) == 0     # same guids -> nothing new
    assert store.item_count() == 2


def test_recent_returns_items(tmp_path):
    store = Store(tmp_path / "r.db")
    store.add_items("feed", parse_rss(RSS))
    recent = store.recent(10)
    assert {i.title for i in recent} == {"First", "Second"}
    assert all(i.source == "feed" for i in recent)


# --- fetcher (over apikit) -----------------------------------------------
def test_fetch_rss_source():
    src = Source("feed", "http://e/rss", "rss")
    items = fetch_source(src, client=mock_client({"http://e": (200, RSS)}))
    assert len(items) == 2 and all(i.source == "feed" for i in items)


def test_fetch_json_source():
    src = Source("api", "http://j/api", "json", {"items_key": "results"})
    items = fetch_source(src, client=mock_client({"http://j": (200, JSON_BODY)}))
    assert [i.title for i in items] == ["T1", "T2"]


def test_refresh_all_stores_and_dedupes(tmp_path):
    store = Store(tmp_path / "r.db")
    store.add_source(Source("feed", "http://e/rss", "rss"))
    store.add_source(Source("api", "http://j/api", "json", {"items_key": "results"}))
    client = mock_client({"http://e": (200, RSS), "http://j": (200, JSON_BODY)})

    first = refresh_all(store, client=client)
    assert first == {"feed": 2, "api": 2}
    second = refresh_all(store, client=client)   # nothing new the second time
    assert second == {"feed": 0, "api": 0}


def test_refresh_all_isolates_a_failing_source(tmp_path):
    store = Store(tmp_path / "r.db")
    store.add_source(Source("ok", "http://e/rss", "rss"))
    store.add_source(Source("bad", "http://bad/x", "rss"))
    client = mock_client({"http://e": (200, RSS), "http://bad": (500, "boom")})

    results = refresh_all(store, client=client)
    assert results["ok"] == 2 and results["bad"] == -1   # one bad feed isn't fatal


# --- digest (over notifykit) ---------------------------------------------
def test_build_notification_lists_items(tmp_path):
    store = Store(tmp_path / "r.db")
    store.add_items("feed", parse_rss(RSS))
    note = build_notification(store.recent(10))
    assert note.fields["count"] == 2
    assert "First" in note.body and "Second" in note.body


def test_send_digest_through_notifier(tmp_path):
    store = Store(tmp_path / "r.db")
    store.add_items("feed", parse_rss(RSS))
    mem = MemoryChannel()
    send_digest(store.recent(10), notifier=Notifier(mem))
    assert mem.last is not None and mem.last.fields["count"] == 2
