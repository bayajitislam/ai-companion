from typing import Any, List, Union

from pydantic import AnyHttpUrl, EmailStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Lashara — Anime AI Characters API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"

    # CORS Origins
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ]

    # Trusted Proxies & Reverse Proxy Security Validation
    TRUSTED_PROXIES: List[str] = ["127.0.0.1", "::1", "testclient"]
    TRUST_ALL_PROXIES: bool = False

    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "ai_companion"
    POSTGRES_PASSWORD: str = "change_me"
    POSTGRES_DB: str = "ai_companion"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: Union[str, None] = None

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: Union[str, None], info: Any = None) -> str:
        if isinstance(v, str) and v.strip():
            return v
        data = info.data if hasattr(info, "data") else {}
        return f"postgresql+asyncpg://{data.get('POSTGRES_USER', 'ai_companion')}:{data.get('POSTGRES_PASSWORD', 'change_me')}@{data.get('POSTGRES_SERVER', 'localhost')}:{data.get('POSTGRES_PORT', 5432)}/{data.get('POSTGRES_DB', 'ai_companion')}"


    # JWT Security
    SECRET_KEY: str = "87a0f7c2d5e4b1a3c6d8e0f2a4b6c8d0e2f4a6b8c0d2e4f6a8b0c2d4e6f8a0b2"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # Admin Initial Superuser Credentials
    FIRST_SUPERUSER_EMAIL: EmailStr = "realbayajitislam@gmail.com"
    FIRST_SUPERUSER_PASSWORD: str = "AdminPassword123!"

    # Google Auth
    GOOGLE_CLIENT_ID: str = ""

    # Email & Spaceship SMTP
    SMTP_HOST: str = "mail.spaceship.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = "contact@bayajitislam.com"
    SMTP_PASSWORD: str = "YOUR_SPACESHIP_SMTP_PASSWORD_HERE"
    EMAILS_FROM_EMAIL: str = "contact@bayajitislam.com"
    EMAILS_FROM_NAME: str = "AI Companion Support"

    # Gemini & AI Providers
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""

    # Cloudinary CDN
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=True, extra="ignore"
    )



settings = Settings()
