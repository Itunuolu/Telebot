import logging
import threading
import time
from collections import defaultdict

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, *, limit_per_minute: int) -> None:
        super().__init__(app)
        self.limit_per_minute = limit_per_minute
        self._fallback_counts: dict[str, int] = defaultdict(int)
        self._fallback_lock = threading.Lock()

    async def dispatch(self, request: Request, call_next) -> Response:
        if self.limit_per_minute <= 0 or self._is_exempt(request):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        allowed, count = self._allow_request(client_ip)
        if not allowed:
            logger.warning(
                "rate_limit_exceeded",
                extra={"client_ip": client_ip, "path": request.url.path, "count": count},
            )
            return JSONResponse(
                status_code=429,
                content={"detail": "rate_limit_exceeded"},
                headers={"Retry-After": "60"},
            )
        return await call_next(request)

    def _is_exempt(self, request: Request) -> bool:
        path = request.url.path
        return path in {"/health", "/metrics", "/docs", "/openapi.json"} or path.startswith(
            "/docs"
        )

    def _allow_request(self, client_ip: str) -> tuple[bool, int]:
        bucket = int(time.time() // 60)
        key = f"signalflow:rate:{client_ip}:{bucket}"
        try:
            import redis

            client = redis.Redis.from_url(settings.redis_url)
            count = int(client.incr(key))
            if count == 1:
                client.expire(key, 90)
            return count <= self.limit_per_minute, count
        except Exception as exc:
            logger.info("Redis rate limiter fallback active: %s", exc)
            fallback_key = f"{client_ip}:{bucket}"
            with self._fallback_lock:
                self._fallback_counts[fallback_key] += 1
                count = self._fallback_counts[fallback_key]
                for stale_key in list(self._fallback_counts):
                    if not stale_key.endswith(f":{bucket}"):
                        self._fallback_counts.pop(stale_key, None)
            return count <= self.limit_per_minute, count
