from app.core.config import Settings


def test_cors_origins_comma_separated(monkeypatch):
    monkeypatch.setenv("BACKEND_CORS_ORIGINS", "https://a.com, https://b.com")
    s = Settings()
    assert s.BACKEND_CORS_ORIGINS == ["https://a.com", "https://b.com"]


def test_cors_origins_valid_json(monkeypatch):
    monkeypatch.setenv("BACKEND_CORS_ORIGINS", '["https://a.com", "https://b.com"]')
    s = Settings()
    assert s.BACKEND_CORS_ORIGINS == ["https://a.com", "https://b.com"]


def test_cors_origins_malformed_multiline_json_with_trailing_comma(monkeypatch):
    monkeypatch.setenv(
        "BACKEND_CORS_ORIGINS",
        '[\n  "https://admin.lashara.lotsofnetwork.com",\n  "https://lashara.lotsofnetwork.com",\n]',
    )
    s = Settings()
    assert s.BACKEND_CORS_ORIGINS == [
        "https://admin.lashara.lotsofnetwork.com",
        "https://lashara.lotsofnetwork.com",
    ]


def test_cors_origins_alias_comma_separated(monkeypatch):
    monkeypatch.delenv("BACKEND_CORS_ORIGINS", raising=False)
    monkeypatch.setenv("CORS_ORIGINS", "https://alias.example.com")
    s = Settings()
    assert s.BACKEND_CORS_ORIGINS == ["https://alias.example.com"]


def test_cors_origins_empty_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("BACKEND_CORS_ORIGINS", "")
    s = Settings()
    assert "https://admin.lashara.lotsofnetwork.com" in s.BACKEND_CORS_ORIGINS
