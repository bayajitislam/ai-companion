import time
from typing import Set
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy import select
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.banned_ip import BannedIP


def get_real_client_ip(request: Request) -> str:
    """Extract real client IP address securely.

    Only trusts `X-Forwarded-For` or `CF-Connecting-IP` headers if the direct peer
    connection (`request.client.host`) is in `settings.TRUSTED_PROXIES` or `settings.TRUST_ALL_PROXIES` is True.
    """
    direct_ip = request.client.host if request.client else "127.0.0.1"

    # If direct connection is NOT from a trusted reverse proxy, ignore client-supplied headers!
    trusted_proxies = set(settings.TRUSTED_PROXIES) | {"127.0.0.1", "::1", "testclient"}
    if not settings.TRUST_ALL_PROXIES and direct_ip not in trusted_proxies:
        return direct_ip

    # Check Cloudflare header first if present from a trusted proxy
    cf_ip = request.headers.get("CF-Connecting-IP")
    if cf_ip and cf_ip.strip():
        return cf_ip.strip()

    # Check X-Forwarded-For header
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For format: client, proxy1, proxy2
        # Extract the leftmost IP representing the client
        parts = [p.strip() for p in forwarded_for.split(",") if p.strip()]
        if parts:
            return parts[0]

    return direct_ip


class IPGuardMiddleware(BaseHTTPMiddleware):
    _banned_ips: Set[str] = set()
    _last_refresh: float = 0.0

    @classmethod
    async def refresh_banned_ips(cls):
        """Fetch all banned IPs from database and update in-memory cache."""
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(BannedIP.ip_address))
                cls._banned_ips = set(result.scalars().all())
                cls._last_refresh = time.time()
        except Exception:
            pass

    async def dispatch(self, request: Request, call_next):
        # Refresh in-memory cache every 60 seconds
        if time.time() - IPGuardMiddleware._last_refresh > 60:
            await IPGuardMiddleware.refresh_banned_ips()

        client_ip = get_real_client_ip(request)

        if client_ip in IPGuardMiddleware._banned_ips:
            return JSONResponse(
                status_code=403,
                content={"detail": "Access Denied: Your IP address has been blocked for security violations."},
            )

        return await call_next(request)
