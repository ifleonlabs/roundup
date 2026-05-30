"""roundup — a content aggregator & digest builder, composed from the ifleonlabs
engine parts: apikit (pull), taskq (schedule), notifykit (push)."""

from .digest import build_notification, send_digest
from .fetcher import fetch_source, refresh_all
from .models import Item, Source
from .parsers import parse, parse_json, parse_rss
from .store import Store

__version__ = "0.1.0"

__all__ = [
    "Source",
    "Item",
    "Store",
    "parse",
    "parse_rss",
    "parse_json",
    "fetch_source",
    "refresh_all",
    "build_notification",
    "send_digest",
]
