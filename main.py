"""Convenience entry point so you can run roundup without installing.

    python main.py add-source hn https://news.ycombinator.com/rss
    python main.py refresh
    python main.py digest
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from roundup.cli import app  # noqa: E402

if __name__ == "__main__":
    app()
