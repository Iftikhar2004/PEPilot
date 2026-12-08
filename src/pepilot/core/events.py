"""Tiny in-process pub/sub that feeds the dashboard's Server-Sent Events stream."""
import asyncio
import json
from datetime import datetime

_subscribers: set[asyncio.Queue] = set()


def subscribe() -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=500)
    _subscribers.add(q)
    return q


def unsubscribe(q: asyncio.Queue) -> None:
    _subscribers.discard(q)


def _default(o):
    if isinstance(o, datetime):
        return o.isoformat()
    return str(o)


def publish(event: dict) -> None:
    data = json.dumps(event, default=_default, ensure_ascii=False)
    for q in list(_subscribers):
        try:
            q.put_nowait(data)
        except asyncio.QueueFull:
            pass
