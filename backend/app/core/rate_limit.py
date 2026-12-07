from collections import defaultdict
from time import monotonic

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class InMemoryRateLimitMiddleware:
    """Small-deployment guardrail for abuse and unexpected provider spend.

    This intentionally has no external dependency. It is per process, so a
    multi-instance deployment should put a provider/API gateway or Redis-backed
    limiter in front of the service as well.
    """

    _AUTH_PATHS = {
        "/api/v1/auth/register/customer",
        "/api/v1/auth/register/owner",
        "/api/v1/auth/login",
        "/api/v1/auth/forgot-password",
        "/api/v1/auth/reset-password",
        "/api/v1/auth/me/phone/request",
        "/api/v1/auth/me/phone/verify",
    }

    def __init__(
        self,
        app: ASGIApp,
        *,
        enabled: bool,
        window_seconds: int,
        auth_limit: int,
        discovery_limit: int,
        ingest_limit: int,
    ) -> None:
        self.app = app
        self.enabled = enabled
        self.window_seconds = max(1, window_seconds)
        self.auth_limit = max(1, auth_limit)
        self.discovery_limit = max(1, discovery_limit)
        self.ingest_limit = max(1, ingest_limit)
        self._hits: dict[tuple[str, str], list[float]] = defaultdict(list)

    def _rule(self, method: str, path: str) -> tuple[str, int] | None:
        if method not in {"POST", "PUT", "PATCH"}:
            return None
        if path in self._AUTH_PATHS:
            return "auth", self.auth_limit
        if path == "/api/v1/locations/nearby":
            return "discovery", self.discovery_limit
        if path.endswith("/heartbeat") or path.startswith("/api/v1/occupancy/"):
            return "ingest", self.ingest_limit
        return None

    @staticmethod
    def _client_key(scope: Scope) -> str:
        client = scope.get("client")
        if client and client[0]:
            return str(client[0])
        return "unknown-client"

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        if not self.enabled or scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        path = str(scope.get("path", ""))
        rule = self._rule(str(scope.get("method", "")), path)
        if rule is None:
            await self.app(scope, receive, send)
            return

        bucket_name, limit = rule
        now = monotonic()
        key = (self._client_key(scope), bucket_name)
        hits = [
            timestamp
            for timestamp in self._hits[key]
            if now - timestamp < self.window_seconds
        ]

        if len(hits) >= limit:
            retry_after = max(
                1, int(self.window_seconds - (now - hits[0]))
            )
            response = JSONResponse(
                {"detail": "Too many requests. Try again later."},
                status_code=429,
                headers={"Retry-After": str(retry_after)},
            )
            await response(scope, receive, send)
            return

        hits.append(now)
        self._hits[key] = hits
        await self.app(scope, receive, send)
