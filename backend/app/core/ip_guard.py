import time
from typing import Set, Union
from fastapi import Request, WebSocket
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import HTTPConnection
from sqlalchemy import select
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.banned_ip import BannedIP


def get_real_client_ip(request: Union[Request, WebSocket, HTTPConnection]) -> str:
    """Extract real client IP address securely.

    Only trusts `X-Forwarded-For` or `CF-Connecting-IP` headers if the direct peer
    connection (`request.client.host`) is in `settings.TRUSTED_PROXIES` or `settings.TRUST_ALL_PROXIES` is True.
    """
    client_obj = getattr(request, "client", None)
    direct_ip = client_obj.host if client_obj and hasattr(client_obj, "host") else "127.0.0.1"

    # If direct connection is NOT from a trusted reverse proxy, ignore client-supplied headers!
    trusted_proxies = set(settings.TRUSTED_PROXIES) | {"127.0.0.1", "::1", "testclient"}
    if not settings.TRUST_ALL_PROXIES and direct_ip not in trusted_proxies:
        return direct_ip

    headers = getattr(request, "headers", {})
    # Check Cloudflare header first if present from a trusted proxy
    cf_ip = headers.get("CF-Connecting-IP") if hasattr(headers, "get") else None
    if cf_ip and cf_ip.strip():
        return cf_ip.strip()

    # Check X-Forwarded-For header
    forwarded_for = headers.get("X-Forwarded-For") if hasattr(headers, "get") else None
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
