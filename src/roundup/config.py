"""Runtime settings (env-overridable)."""

from __future__ import annotations

import os

DB_PATH = os.environ.get("ROUNDUP_DB", "roundup.db")
QUEUE_PATH = os.environ.get("ROUNDUP_QUEUE", "roundup-queue.db")
CACHE_TTL = float(os.environ.get("ROUNDUP_CACHE_TTL", "300"))
HTTP_TIMEOUT = float(os.environ.get("ROUNDUP_TIMEOUT", "15"))
