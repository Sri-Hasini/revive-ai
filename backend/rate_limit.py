"""Small in-process rate limiter for the single-process hackathon demo.

For a multi-worker/public deployment replace this with Redis-backed limiting.
"""
from collections import defaultdict, deque
from threading import Lock
from time import monotonic
import re
from fastapi import Request
from fastapi.responses import JSONResponse

WINDOW_SECONDS = 60
AUTH_LIMIT = 8
API_LIMIT = 60
_hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_lock = Lock()

async def rate_limit_middleware(request: Request, call_next):
    path = request.url.path
    if not path.startswith('/api/') or path == '/api/health':
        return await call_next(request)

    client_ip = request.client.host if request.client else 'unknown'
    normalized_path = re.sub(r'/[0-9]+(?=/|$)', '/{id}', path)
    key = (client_ip, normalized_path)
    limit = AUTH_LIMIT if path in ('/api/auth/login', '/api/auth/register') else API_LIMIT
    now = monotonic()
    with _lock:
        bucket = _hits[key]
        while bucket and now - bucket[0] >= WINDOW_SECONDS:
            bucket.popleft()
        if len(bucket) >= limit:
            retry_after = max(1, int(WINDOW_SECONDS - (now - bucket[0])))
            return JSONResponse(
                status_code=429,
                content={'detail': 'Too many requests. Please try again shortly.'},
                headers={'Retry-After': str(retry_after)},
            )
        bucket.append(now)
    return await call_next(request)


def reset_rate_limits_for_tests():
    with _lock:
        _hits.clear()
