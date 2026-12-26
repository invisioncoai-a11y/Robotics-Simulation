import hmac
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional
from fastapi import Header, HTTPException, Request, status

from app.configuration import settings


class SlidingWindowRateLimiter:
    """Thread-safe in-memory per-client sliding-window rate limiter."""

    def __init__(self) -> None:
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: float = 60.0) -> bool:
        if limit <= 0:
            return True
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


write_rate_limiter = SlidingWindowRateLimiter()


def _extract_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        first_hop = forwarded_for.split(",")[0].strip()
        if first_hop:
            return first_hop
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def require_write_access(
    request: Request,
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
) -> None:
    """Protect mutating/compute endpoints when API_ACCESS_TOKEN is configured.

    Read-only endpoints remain open for academic demonstration while write operations
    (creating/updating/deleting mazes, launching or cancelling experiments) require
    a matching token whenever API_ACCESS_TOKEN is non-empty.
    """
    configured_token = (settings.api_access_token or "").strip()
    if configured_token:
        supplied_token = (x_api_key or "").strip()
        if not supplied_token and authorization:
            parts = authorization.split(" ", 1)
            if len(parts) == 2 and parts[0].lower() == "bearer":
                supplied_token = parts[1].strip()
        if not supplied_token or not hmac.compare_digest(supplied_token, configured_token):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Valid API access token required for write operations.",
            )

    client_ip = _extract_client_ip(request)
    if not write_rate_limiter.check(client_ip, settings.rate_limit_requests_per_minute):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded for write operations. Please wait a minute before retrying.",
        )
