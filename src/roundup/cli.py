"""Command-line interface for roundup."""

from __future__ import annotations

import json
import sys

import typer
from rich.console import Console
from rich.table import Table

from . import config
from .digest import send_digest
from .fetcher import build_client, fetch_source, refresh_all
from .models import Source
from .store import Store

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass

app = typer.Typer(
    help="roundup — aggregate items from RSS/JSON sources and build digests.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


def _store() -> Store:
    return Store(config.DB_PATH)


@app.command("add-source")
def add_source(
    name: str = typer.Argument(..., help="A short name for the source."),
    url: str = typer.Argument(..., help="Feed/API URL."),
    kind: str = typer.Option("rss", "--kind", help="rss or json."),
    config_json: str = typer.Option("{}", "--config", help="JSON parser config (json kind)."),
) -> None:
    """Add or update a source."""
    _store().add_source(Source(name=name, url=url, kind=kind, config=json.loads(config_json)))
    console.print(f"[green]Saved source[/green] [cyan]{name}[/cyan] ({kind})")


@app.command()
def sources() -> None:
    """List configured sources."""
    rows = _store().sources()
    if not rows:
        console.print("[yellow]No sources yet. Add one with 'roundup add-source'.[/yellow]")
        return
    table = Table(title="sources")
    for col in ("name", "kind", "url"):
        table.add_column(col)
    for s in rows:
        table.add_row(s.name, s.kind, s.url)
    console.print(table)


@app.command()
def refresh(name: str = typer.Argument(None, help="Source to refresh (default: all).")) -> None:
    """Pull new items from one source or all of them."""
    store = _store()
    if name:
        source = store.get_source(name)
        if source is None:
            console.print(f"[red]No such source:[/red] {name}")
            raise typer.Exit(1)
        client = build_client()
        try:
            new = store.add_items(name, fetch_source(source, client=client))
        finally:
            client.close()
        console.print(f"[green]{name}: {new} new item(s)[/green]")
        return
    for src, n in refresh_all(store).items():
        tag = "[red]error[/red]" if n < 0 else f"[green]{n} new[/green]"
        console.print(f"  {src}: {tag}")


@app.command()
def items(limit: int = typer.Option(20, "--limit"),
          source: str = typer.Option(None, "--source")) -> None:
    """Show recently aggregated items."""
    rows = _store().recent(limit, source=source)
    if not rows:
        console.print("[yellow]No items yet — run 'roundup refresh'.[/yellow]")
        return
    for it in rows:
        console.print(f"[cyan]{it.source}[/cyan]  {it.title}")
        if it.url:
            console.print(f"    [dim]{it.url}[/dim]")


@app.command()
def digest(limit: int = typer.Option(20, "--limit", help="Items to include."),
           webhook: str = typer.Option(None, "--webhook", help="Also POST the digest here.")) -> None:
    """Build a digest of recent items and print (and optionally POST) it."""
    rows = _store().recent(limit)
    note = send_digest(rows, webhook_url=webhook)
    console.print(f"\n[bold]{note.title}[/bold]")


@app.command()
def worker(burst: bool = typer.Option(False, "--burst", help="Drain queued refreshes, then exit.")) -> None:
    """Run a taskq worker that executes queued source refreshes."""
    from taskq import Worker

    from .tasks import queue

    n = Worker(queue).run(burst=burst,
                          on_event=lambda kind, job: console.print(f"#{job.id} {job.task} {kind}"))
    if burst:
        console.print(f"[green]Processed {n} refresh(es).[/green]")


@app.command()
def serve(host: str = typer.Option("127.0.0.1", "--host"),
          port: int = typer.Option(8000, "--port", "-p")) -> None:
    """Run the web server (API + dashboard)."""
    import uvicorn

    uvicorn.run("roundup.app:app", host=host, port=port)


if __name__ == "__main__":
    app()
