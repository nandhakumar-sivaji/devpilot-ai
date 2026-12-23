"""Origin check, body size limit, response headers and access log. Plain ASGI, so it is cheap."""

import logging
import time
import uuid
from urllib.parse import urlsplit

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import get_settings
from app.core.errors import error_body

logger = logging.getLogger("devpilot.access")
MAX_BODY = 1_000_000


class SecurityMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)
        request_id = uuid.uuid4().hex[:16]
        started = time.perf_counter()
        status = 500

        async def guarded_send(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                out = MutableHeaders(scope=message)
                out["X-Request-Id"] = request_id
                out["X-Content-Type-Options"] = "nosniff"
                out["Referrer-Policy"] = "no-referrer"
                out["X-Frame-Options"] = "DENY"
                out.setdefault("Cache-Control", "no-store")
            await send(message)

        async def reject(code: int, name: str, text: str) -> None:
            await JSONResponse(error_body(name, text), code)(scope, receive, guarded_send)

        try:
            if scope["method"] in {"GET", "HEAD", "OPTIONS"}:
                await self.app(scope, receive, guarded_send)
            elif not self._same_origin(headers):
                await reject(403, "origin_rejected", "This request came from another site.")
            else:
                body = await self._read_body(receive)
                if body is None:
                    await reject(413, "too_large", "The request is larger than 1 MB.")
                else:
                    await self.app(scope, self._replay(body, receive), guarded_send)
        finally:
            # The path only: a query string can hold search text.
            elapsed = (time.perf_counter() - started) * 1000
            logger.info("%s %s %s %.0fms id=%s", scope["method"], scope["path"], status, elapsed, request_id)

    @staticmethod
    async def _read_body(receive: Receive) -> bytes | None:
        """Counts the real bytes, because a chunked request has no Content-Length."""
        body = b""
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return body
            body += message.get("body", b"")
            if len(body) > MAX_BODY:
                return None
            if not message.get("more_body"):
                return body

    @staticmethod
    def _replay(body: bytes, receive: Receive) -> Receive:
        sent = False

        async def replay() -> Message:
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        return replay

    @staticmethod
    def _same_origin(headers: Headers) -> bool:
        origin = headers.get("origin")
        if origin is None:  # Command-line tools send neither header. Browsers send at least one.
            return headers.get("sec-fetch-site", "same-origin") in {"same-origin", "none"}
        settings = get_settings()
        expected = urlsplit(settings.frontend_url)
        from_docs = settings.docs_enabled and origin == f"http://{headers.get('host')}"
        return origin == f"{expected.scheme}://{expected.netloc}" or from_docs
