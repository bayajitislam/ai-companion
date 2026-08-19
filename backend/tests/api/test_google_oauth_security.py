import pytest
from unittest.mock import patch
from httpx import AsyncClient

from app.core.config import settings
from app.core.security import verify_google_id_token


def test_verify_google_id_token_trusted_audience():
    """1. Valid Google token with trusted audience -> ACCEPT."""
    mock_payload = {
        "iss": "https://accounts.google.com",
        "aud": "trusted-client-id-123",
        "sub": "google-user-id-456",
        "email": "user@example.com",
        "email_verified": True,
        "name": "Test User",
    }

    with patch("google.oauth2.id_token.verify_oauth2_token", return_value=mock_payload):
        res = verify_google_id_token("valid_token_string", client_id="trusted-client-id-123")
        assert res is not None
        assert res["email"] == "user@example.com"
        assert res["aud"] == "trusted-client-id-123"


def test_verify_google_id_token_untrusted_audience():
    """2. Valid Google token with untrusted audience -> REJECT."""
    mock_payload = {
        "iss": "https://accounts.google.com",
        "aud": "malicious-attacker-client-id",
        "sub": "google-user-id-456",
        "email": "user@example.com",
        "email_verified": True,
    }

    with patch("google.oauth2.id_token.verify_oauth2_token", return_value=mock_payload):
        res = verify_google_id_token("valid_token_string", client_id="trusted-client-id-123")
        assert res is None


def test_verify_google_id_token_missing_audience():
    """3. Missing audience -> REJECT."""
    mock_payload = {
        "iss": "https://accounts.google.com",
        "sub": "google-user-id-456",
        "email": "user@example.com",
        "email_verified": True,
    }

    with patch("google.oauth2.id_token.verify_oauth2_token", return_value=mock_payload):
        res = verify_google_id_token("valid_token_string", client_id="trusted-client-id-123")
        assert res is None


def test_verify_google_id_token_wrong_issuer():
    """4. Wrong issuer -> REJECT."""
    mock_payload = {
        "iss": "https://malicious-issuer.com",
        "aud": "trusted-client-id-123",
        "sub": "google-user-id-456",
        "email": "user@example.com",
        "email_verified": True,
    }

    with patch("google.oauth2.id_token.verify_oauth2_token", return_value=mock_payload):
        res = verify_google_id_token("valid_token_string", client_id="trusted-client-id-123")
        assert res is None


def test_verify_google_id_token_invalid_or_expired():
    """5. Invalid/expired token -> REJECT."""
    with patch("google.oauth2.id_token.verify_oauth2_token", side_effect=ValueError("Token expired")):
        res = verify_google_id_token("expired_token_string", client_id="trusted-client-id-123")
        assert res is None


def test_verify_google_id_token_missing_identity():
    """6. Missing required identity information -> REJECT."""
    # Missing sub
    mock_no_sub = {
        "iss": "https://accounts.google.com",
        "aud": "trusted-client-id-123",
        "email": "user@example.com",
        "email_verified": True,
    }
    # Missing email
    mock_no_email = {
        "iss": "https://accounts.google.com",
        "aud": "trusted-client-id-123",
        "sub": "google-user-id-456",
        "email_verified": True,
    }

    with patch("google.oauth2.id_token.verify_oauth2_token", return_value=mock_no_sub):
        assert verify_google_id_token("valid_token", client_id="trusted-client-id-123") is None

    with patch("google.oauth2.id_token.verify_oauth2_token", return_value=mock_no_email):
        assert verify_google_id_token("valid_token", client_id="trusted-client-id-123") is None


def test_verify_google_id_token_unverified_email():
    """Unverified email -> REJECT."""
    mock_unverified = {
        "iss": "https://accounts.google.com",
        "aud": "trusted-client-id-123",
        "sub": "google-user-id-456",
        "email": "unverified@example.com",
        "email_verified": False,
    }

    with patch("google.oauth2.id_token.verify_oauth2_token", return_value=mock_unverified):
        assert verify_google_id_token("valid_token", client_id="trusted-client-id-123") is None


@pytest.mark.asyncio
async def test_google_login_endpoint_success(client: AsyncClient):
    """7. Existing Google login endpoint behavior works with valid token."""
    mock_payload = {
        "iss": "https://accounts.google.com",
        "aud": "trusted-client-id-123",
        "sub": "google-sub-789",
        "email": "oauth_user@example.com",
        "email_verified": True,
        "name": "OAuth User",
    }

    with patch("app.api.v1.endpoints.auth.verify_google_id_token", return_value=mock_payload):
        res = await client.post("/api/v1/auth/google", json={"id_token": "valid_token_xyz"})
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
