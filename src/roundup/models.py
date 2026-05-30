"""Core data types for roundup."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Source:
    """A place to pull items from."""

    name: str
    url: str
    kind: str = "rss"                       # "rss" | "json"
    config: dict[str, Any] = field(default_factory=dict)  # parser hints (json)


@dataclass
class Item:
    """A single aggregated entry."""

    guid: str                               # stable per-source dedupe key
    title: str
    url: str = ""
    summary: str = ""
    published: str = ""
    source: str = ""                        # source name, set on store
