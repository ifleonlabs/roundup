"""Turn a fetched response into Items — RSS/Atom XML, or JSON.

The JSON parser is config-driven (keys for the item list and fields), so most
JSON APIs can be aggregated without code.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any

from .models import Item, Source


def parse(source: Source, *, text: str | None = None, json_data: Any = None) -> list[Item]:
    """Dispatch to the right parser for the source's kind."""
    if source.kind == "json":
        return parse_json(json_data, source.config)
    return parse_rss(text or "")


# --- RSS / Atom ----------------------------------------------------------
def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()  # strip any XML namespace


def _find_text(entry: ET.Element, names: set[str]) -> str:
    for child in entry:
        if _local(child.tag) in names:
            if child.text and child.text.strip():
                return child.text.strip()
            href = child.attrib.get("href")  # Atom <link href="…"/>
            if href:
                return href.strip()
    return ""


def parse_rss(text: str) -> list[Item]:
    """Parse an RSS 2.0 or Atom feed into Items."""
    if not text.strip():
        return []
    root = ET.fromstring(text)
    items: list[Item] = []
    for el in root.iter():
        if _local(el.tag) not in ("item", "entry"):
            continue
        title = _find_text(el, {"title"})
        url = _find_text(el, {"link"})
        summary = _find_text(el, {"description", "summary", "content"})
        published = _find_text(el, {"pubdate", "published", "updated"})
        guid = _find_text(el, {"guid", "id"}) or url or title
        items.append(Item(guid=guid, title=title, url=url, summary=summary,
                          published=published))
    return items


# --- JSON ----------------------------------------------------------------
def _dig(data: Any, path: str | None) -> Any:
    if not path:
        return data
    for part in path.split("."):
        data = data[part]
    return data


def _get(obj: Any, key: str, default: str = "") -> str:
    if isinstance(obj, dict) and key in obj and obj[key] is not None:
        return str(obj[key])
    return default


def parse_json(data: Any, config: dict[str, Any]) -> list[Item]:
    """Parse a JSON payload into Items, guided by ``config`` keys.

    Config keys: ``items_key`` (dotted path to the list), ``title_key``,
    ``url_key``, ``summary_key``, ``published_key``, ``id_key``.
    """
    items_key = config.get("items_key")
    title_key = config.get("title_key", "title")
    url_key = config.get("url_key", "url")
    summary_key = config.get("summary_key", "summary")
    published_key = config.get("published_key", "published")
    id_key = config.get("id_key") or url_key

    rows = _dig(data, items_key)
    if not isinstance(rows, list):
        return []

    items: list[Item] = []
    for obj in rows:
        title = _get(obj, title_key)
        url = _get(obj, url_key)
        guid = _get(obj, id_key) or url or title
        items.append(Item(guid=guid, title=title, url=url,
                          summary=_get(obj, summary_key),
                          published=_get(obj, published_key)))
    return items
