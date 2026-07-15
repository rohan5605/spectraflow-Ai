"""
Lightweight in-memory rate limiter. Sufficient for a single-instance
demo/hackathon deployment; a multi-instance production deployment would
swap this for a shared store (e.g. Redis) behind the same interface --
callers never touch the storage directly.
"""
import time
from collections import defaultdict, deque

from fastapi import Request
from starlette.responses import JSONResponse

from app.core.constants import RATE_LIMIT_MAX_REQUESTS, RATE_LIMIT_WINDOW_SECONDS

_request_log: dict[str, deque] = defaultdict(deque)


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def rate_limit_middleware(request: Request, call_next):
    key = _client_key(request)
    now = time.monotonic()
    window = _request_log[key]

    while window and now - window[0] > RATE_LIMIT_WINDOW_SECONDS:
        window.popleft()

    if len(window) >= RATE_LIMIT_MAX_REQUESTS:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded. Please slow down and try again shortly."},
            headers={"Retry-After": str(RATE_LIMIT_WINDOW_SECONDS)},
        )

    window.append(now)
    return await call_next(request)
