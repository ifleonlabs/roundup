"""Fetching sources over apikit, then parsing into Items."""

from __future__ import annotations

from apikit import ApiClient, ResponseCache, RetryPolicy

from . import config
from .models import Item, Source
from .parsers import parse
from .store import Store


def build_client(*, client: ApiClient | None = None) -> ApiClient:
    """An apikit client tuned for polling feeds. Inject one in tests."""
    if client is not None:
        return client
    return ApiClient(
        timeout=config.HTTP_TIMEOUT,
        retry=RetryPolicy(max_retries=2),
        cache=ResponseCache(ttl=config.CACHE_TTL),
    )


def fetch_source(source: Source, *, client: ApiClient) -> list[Item]:
    """Fetch one source and parse it into Items (tagged with the source name)."""
    response = client.get(source.url)
    if source.kind == "json":
        items = parse(source, json_data=response.json())
    else:
        items = parse(source, text=response.text)
    for item in items:
        item.source = source.name
    return items


def refresh_all(store: Store, *, client: ApiClient | None = None) -> dict[str, int]:
    """Refresh every source. Returns {source: new_item_count} (-1 on error)."""
    own = client is None
    client = build_client(client=client)
    results: dict[str, int] = {}
    try:
        for source in store.sources():
            try:
                items = fetch_source(source, client=client)
                results[source.name] = store.add_items(source.name, items)
            except Exception:
                results[source.name] = -1   # keep going; one bad feed isn't fatal
    finally:
        if own:
            client.close()
    return results
