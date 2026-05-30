"""taskq integration: refresh a source as a durable background job.

Schedule these (e.g. via cron or `taskq enqueue`) and run a worker to poll
feeds on an interval without blocking anything.
"""

from __future__ import annotations

from taskq import TaskQueue

from . import config
from .fetcher import build_client, fetch_source
from .store import Store

queue = TaskQueue(config.QUEUE_PATH)


@queue.task(name="refresh_source", max_retries=2)
def refresh_source(name: str) -> str:
    """Fetch a single source by name and store any new items."""
    store = Store(config.DB_PATH)
    source = store.get_source(name)
    if source is None:
        return "missing"
    client = build_client()
    try:
        items = fetch_source(source, client=client)
        new = store.add_items(name, items)
    finally:
        client.close()
    return f"{new} new"
