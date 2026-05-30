"""Building and sending digests via notifykit."""

from __future__ import annotations

from notifykit import ConsoleChannel, Level, Notification, Notifier, WebhookChannel

from .models import Item


def build_notification(items: list[Item], *, title: str | None = None) -> Notification:
    """Turn a list of items into a digest Notification."""
    n = len(items)
    head = title or f"Roundup: {n} new item{'' if n == 1 else 's'}"
    lines = [f"- {it.title} ({it.url})" if it.url else f"- {it.title}" for it in items]
    body = "\n".join(lines) if lines else "No new items."
    return Notification(title=head, body=body, level=Level.INFO,
                        fields={"count": n}, source="roundup")


def send_digest(items: list[Item], *, notifier: Notifier | None = None,
                webhook_url: str | None = None) -> Notification:
    """Send a digest. Defaults to console (plus a webhook if given)."""
    note = build_notification(items)
    if notifier is None:
        channels = [ConsoleChannel()]
        if webhook_url:
            channels.append(WebhookChannel(webhook_url))
        notifier = Notifier(*channels)
    notifier.send(note)
    return note
