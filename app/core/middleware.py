"""HTTP middleware: request ID + structured access log.

Implemented as a pure ASGI middleware (rather than ``BaseHTTPMiddleware``)
so it composes cleanly with ``httpx.ASGITransport`` in tests and avoids
the "Future attached to a different loop" issue.
"""

import time
import uuid
from typing import Any

import structlog
from fastapi import FastAPI

logger = structlog.get_logger("http")


class RequestContextMiddleware:
    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = uuid.uuid4().hex
        for name, value in scope.get("headers", []):
            if name == b"x-request-id":
                request_id = value.decode()
                break

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)
        start = time.perf_counter()
        status_code_holder: dict[str, int] = {"status": 500}

        async def send_wrapper(message: dict) -> None:
            if message["type"] == "http.response.start":
                status_code_holder["status"] = message["status"]
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", request_id.encode()))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception:
            logger.exception(
                "request_failed",
                method=scope.get("method"),
                path=scope.get("path"),
            )
            raise
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.info(
                "request_completed",
                method=scope.get("method"),
                path=scope.get("path"),
                status_code=status_code_holder["status"],
                duration_ms=round(duration_ms, 2),
            )


def install_middleware(app: FastAPI) -> None:
    app.add_middleware(RequestContextMiddleware)
