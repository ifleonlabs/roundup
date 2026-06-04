# roundup

A **content aggregator & digest builder**. Point it at RSS/JSON sources, and roundup pulls new items on a schedule, dedupes and stores them, and builds a digest it can print or push to a webhook.

This is **project #15** in a progressive Python series, and a **skeleton top app** — working machinery now, UI in a later design pass. It's **pure composition** of the lower engine parts (no new heavy part):

- **[apikit](https://github.com/ifleonlabs/apikit)** pulls each source (timeout, retry, response cache)
- **[taskq](https://github.com/ifleonlabs/taskq)** runs refreshes as durable background jobs
- **[notifykit](https://github.com/ifleonlabs/notifykit)** pushes the digest out

```toml
[tool.uv.sources]
apikit    = { git = "https://github.com/ifleonlabs/apikit" }
taskq     = { git = "https://github.com/ifleonlabs/taskq" }
notifykit = { git = "https://github.com/ifleonlabs/notifykit" }
```

## Install

```bash
git clone https://github.com/ifleonlabs/roundup.git
cd roundup
uv sync
```

## Web app — one command

roundup has a **React frontend** (Vite + TypeScript) over a FastAPI API. Run both together:

```bash
uv sync
python dev.py                 # API on :8000 + Vite dev server on :5173
# open http://127.0.0.1:5173  (first run installs the frontend deps)
```

Add RSS/JSON sources, hit **Refresh all**, browse the items feed, and **Build digest** (preview it, or send it to a webhook). `dev.py` proxies `/api` to the backend (no CORS); Ctrl+C stops both.

For production: `cd frontend && npm install && npm run build`, then `uv run roundup serve` (FastAPI serves the built app at http://127.0.0.1:8000).

## CLI

```bash
roundup add-source hn https://news.ycombinator.com/rss
roundup add-source gh "https://api.github.com/repos/ifleonlabs/roundup/commits" \
        --kind json --config '{"items_key": "", "title_key": "sha", "url_key": "html_url"}'

roundup refresh                 # pull new items from every source (dedup'd)
roundup items --limit 10        # show what was aggregated
roundup digest                  # build a digest (print it)
roundup digest --webhook https://hooks.slack.com/…   # …and POST it
roundup serve                   # just the web server
```

### Background refresh

Schedule refreshes as taskq jobs and run a worker:

```bash
taskq enqueue roundup.tasks:queue refresh_source --args '["hn"]'
roundup worker                  # claims and runs queued refreshes
```

## Sources

| Kind | Parsing |
|---|---|
| `rss` | RSS 2.0 and Atom (`<item>` / `<entry>` → title, link, summary, guid) |
| `json` | config-driven: `items_key` (dotted path to the list), `title_key`, `url_key`, `summary_key`, `published_key`, `id_key` |

Items dedupe on `(source, guid)` — re-running `refresh` only stores what's new.

## As a library

```python
from roundup import Store, Source, refresh_all, send_digest

store = Store("roundup.db")
store.add_source(Source("hn", "https://news.ycombinator.com/rss"))
refresh_all(store)                      # {"hn": 12}
send_digest(store.recent(20))           # prints a digest
```

## How it flows

```
sources ──apikit GET──▶ parse (rss/json) ──▶ dedupe+store (SQLite)
                                                    │
                          taskq worker ◀── refresh jobs
                                                    │
                                recent items ──▶ notifykit ──▶ console / webhook
```

## Development

```bash
uv sync
uv run pytest        # 13 tests, fully offline (feeds via apikit MockTransport)
```

## Project layout

```
roundup/
├── pyproject.toml          # depends on apikit + taskq + notifykit (from GitHub)
├── main.py
├── src/roundup/
│   ├── models.py           # Source / Item
│   ├── parsers.py          # RSS/Atom + JSON parsing
│   ├── store.py            # SQLite sources + items (dedupe)
│   ├── fetcher.py          # pull via apikit -> parse -> items
│   ├── digest.py           # build + send digests via notifykit
│   ├── tasks.py            # taskq refresh job
│   └── cli.py              # add-source / refresh / items / digest / worker
└── tests/
```

## License

MIT
