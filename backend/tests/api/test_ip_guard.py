import pytest
import time
from fastapi import Request
from app.core.config import settings
from app.core.ip_guard import get_real_client_ip, IPGuardMiddleware
from app.models.banned_ip import BannedIP
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


def create_mock_request(client_ip: str, headers: dict = None) -> Request:
    """Helper to construct FastAPI request object for testing IP extraction."""
    headers_tuples = []
    if headers:
        for k, v in headers.items():
            headers_tuples.append((k.lower().encode("latin1"), v.encode("latin1")))

    scope = {
        "type": "http",
        "client": (client_ip, 50000),
        "headers": headers_tuples,
    }
    return Request(scope)


def test_direct_untrusted_request_ignores_forged_x_forwarded_for():
    """Verify that requests from untrusted direct IPs ignore client-supplied X-Forwarded-For headers."""
    # Untrusted direct client IP (not in TRUSTED_PROXIES)
    untrusted_direct_ip = "203.0.113.50"
    forged_header = {"X-Forwarded-For": "1.1.1.1"}

    req = create_mock_request(untrusted_direct_ip, forged_header)
    extracted_ip = get_real_client_ip(req)

    # Must return untrusted_direct_ip, NOT the forged 1.1.1.1 header!
    assert extracted_ip == untrusted_direct_ip


def test_trusted_proxy_parses_valid_x_forwarded_for():
    """Verify that requests from trusted proxy IPs parse X-Forwarded-For headers."""
    # Trusted proxy IP (127.0.0.1 is in TRUSTED_PROXIES)
    trusted_proxy_ip = "127.0.0.1"
    headers = {"X-Forwarded-For": "198.51.100.22"}

    req = create_mock_request(trusted_proxy_ip, headers)
    extracted_ip = get_real_client_ip(req)

    assert extracted_ip == "198.51.100.22"


def test_multiple_x_forwarded_for_values_extracts_leftmost_client_ip():
    """Verify that comma-separated X-Forwarded-For headers extract the leftmost client IP."""
    trusted_proxy_ip = "127.0.0.1"
    headers = {"X-Forwarded-For": "198.51.100.22, 10.0.0.1, 10.0.0.2"}

    req = create_mock_request(trusted_proxy_ip, headers)
    extracted_ip = get_real_client_ip(req)

    assert extracted_ip == "198.51.100.22"


def test_cloudflare_cf_connecting_ip_header():
    """Verify that CF-Connecting-IP header is prioritized when coming from a trusted proxy."""
    trusted_proxy_ip = "127.0.0.1"
    headers = {"CF-Connecting-IP": "198.51.100.33"}

    req = create_mock_request(trusted_proxy_ip, headers)
    extracted_ip = get_real_client_ip(req)

    assert extracted_ip == "198.51.100.33"


def test_no_forwarded_headers_returns_direct_ip():
    """Verify that requests without forwarded headers return direct peer IP."""
    req = create_mock_request("198.51.100.44")
    extracted_ip = get_real_client_ip(req)

    assert extracted_ip == "198.51.100.44"


@pytest.mark.asyncio
async def test_banned_ip_middleware_blocks_request(client: AsyncClient):
    """Verify that IPGuardMiddleware blocks banned client IP addresses with 403 Forbidden."""
    banned_ip = "198.51.100.99"
    IPGuardMiddleware._banned_ips.add(banned_ip)
    IPGuardMiddleware._last_refresh = time.time()

    # Make request simulating banned IP from trusted proxy
    res = await client.get(
        "/api/v1/health",
        headers={"X-Forwarded-For": banned_ip},
    )
    assert res.status_code == 403
    assert "Access Denied" in res.json()["detail"]

    # Cleanup
    IPGuardMiddleware._banned_ips.remove(banned_ip)
