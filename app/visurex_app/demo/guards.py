"""Bound the sample workspace's write volume and reject web uploads."""

from collections import OrderedDict, deque
from threading import Lock
from time import monotonic

from fastapi import Request
from fastapi.responses import PlainTextResponse


class DemoGuard:
    def __init__(self, app, writes: int = 30):
        self.app = app
        self.writes = writes
        self.recent = OrderedDict()
        self.lock = Lock()

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            request = Request(scope, receive)
            if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
                if request.headers.get("content-type", "").lower().startswith(
                    ("multipart/", "image/", "application/octet-stream")
                ):
                    await PlainTextResponse("The demo keeps only its sample pictures.", status_code=403)(
                        scope, receive, send
                    )
                    return
                session_id = request.session.get("id")
                source = session_id or (scope["client"][0] if scope.get("client") else "local")
                now = monotonic()
                with self.lock:
                    calls = self.recent.pop(source, deque())
                    while calls and calls[0] <= now - 60:
                        calls.popleft()
                    admitted = len(calls) < self.writes
                    if admitted:
                        calls.append(now)
                    self.recent[source] = calls
                    while len(self.recent) > 2048:
                        self.recent.popitem(last=False)
                if not admitted:
                    await PlainTextResponse("Pause a minute before trying again.", status_code=429)(
                        scope, receive, send
                    )
                    return
        await self.app(scope, receive, send)
