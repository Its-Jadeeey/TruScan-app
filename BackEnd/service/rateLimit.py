"""Small in-memory rate limiter shared by /analyze/ and /report/.

It resets when the server restarts. Each app install sends a random X-Device-Id,
so the limit is per device even on shared Wi-Fi; a larger per-IP limit is kept as
a backstop against fake device IDs.
"""
import threading
import time
from collections import defaultdict, deque
from typing import Optional

from fastapi import HTTPException, Request

_hits = defaultdict(deque)
_lock = threading.Lock()
_last_sweep = 0.0


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")  # set by Render's proxy
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def allow(key: str, limit: int, window: int) -> bool:
    """True if `key` has made fewer than `limit` calls in the last `window` seconds."""
    global _last_sweep
    now = time.time()
    with _lock:
        # Forget keys that have been quiet for a whole window (keeps memory bounded).
        if now - _last_sweep > window:
            for k in [k for k, v in _hits.items() if not v or now - v[-1] > window]:
                del _hits[k]
            _last_sweep = now
        hits = _hits[key]
        while hits and now - hits[0] > window:
            hits.popleft()
        if len(hits) >= limit:
            return False
        hits.append(now)
        return True


def enforce(request: Request, device_id: Optional[str], scope: str,
            per_device: int, per_ip: int, window: int, message: str) -> None:
    """Raise HTTP 429 when the caller is over the limit for this scope."""
    ip = client_ip(request)
    device = (device_id or "").strip()[:64]
    if device:
        ok = allow(f"{scope}:dev:{device}", per_device, window) and allow(f"{scope}:ip:{ip}", per_ip, window)
    else:  # older app versions send no device ID
        ok = allow(f"{scope}:ip:{ip}", per_device, window)
    if not ok:
        raise HTTPException(status_code=429, detail=message)