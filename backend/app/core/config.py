from typing import Annotated, Any, List, Optional, Union

from pydantic import AliasChoices, AnyHttpUrl, EmailStr, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Lashara — Anime AI Characters API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"

    # CORS Origins
    BACKEND_CORS_ORIGINS: Annotated[List[str], NoDecode] = Field(
        default=[
            "http://localhost:3000",
            "http://localhost:8000",
            "http://localhost",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8000",
            "https://admin.lashara.lotsofnetwork.com",
            "https://lashara.lotsofnetwork.com",
        ],
        validation_alias=AliasChoices("BACKEND_CORS_ORIGINS", "CORS_ORIGINS", "cors_origins"),
    )

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            raw = v.strip()
            if raw.startswith("["):
                import json
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, list):
                        origins = [str(i).strip() for i in parsed if str(i).strip()]
                        if origins:
                            return origins
                except Exception:
                    # Handle malformed JSON lists (e.g., trailing commas in Vercel env vars)
                    inner = raw.strip("[]")
                    origins = [
                        item.strip().strip("\"'")
                        for item in inner.replace("\n", ",").split(",")
                        if item.strip().strip("\"'")
                    ]
                    if origins:
                        return origins
            elif raw:
                origins = [
                    i.strip().strip("\"'")
                    for i in raw.split(",")
                    if i.strip().strip("\"'")
                ]
                if origins:
                    return origins
        elif isinstance(v, list):
            return [str(i).strip() for i in v if str(i).strip()]
        return [
            "http://localhost:3000",
            "http://localhost:8000",
            "http://localhost",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8000",
            "https://admin.lashara.lotsofnetwork.com",
            "https://lashara.lotsofnetwork.com",
        ]


    # Trusted Proxies & Reverse Proxy Security Validation
    TRUSTED_PROXIES: List[str] = ["127.0.0.1", "::1", "testclient"]
    TRUST_ALL_PROXIES: bool = False

    # Google Play Billing (Direct Server Verification & RTDN)
    GOOGLE_PLAY_PACKAGE_NAME: str = "com.lashara.ai"
    GOOGLE_PLAY_SERVICE_ACCOUNT_PATH: str = "google_play_service_account.json"
    GOOGLE_PLAY_SERVICE_ACCOUNT_JSON: Optional[str] = None
    GOOGLE_PLAY_RTDN_TOKEN: Optional[str] = None
    GOOGLE_PLAY_RTDN_AUDIENCE: Optional[str] = None

    # Redis (Optional: Used for distributed concurrency & rate limiting when scaling horizontally)
    REDIS_URL: Optional[str] = None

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
        data = info.data if hasattr(info, "data") else {}
        server = data.get("POSTGRES_SERVER", "localhost")
        user = data.get("POSTGRES_USER", "ai_companion")
        password = data.get("POSTGRES_PASSWORD", "change_me")
        port = data.get("POSTGRES_PORT", 5432)
        db = data.get("POSTGRES_DB", "ai_companion")

        if isinstance(v, str) and v.strip():
            if server != "localhost" and "@localhost" in v:
                v = v.replace("@localhost", f"@{server}")
            if v.startswith("postgres://"):
                v = v.replace("postgres://", "postgresql+asyncpg://", 1)
            elif v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
                v = v.replace("postgresql://", "postgresql+asyncpg://", 1)
            return v
        return f"postgresql+asyncpg://{user}:{password}@{server}:{port}/{db}"

    # JWT Security
    SECRET_KEY: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # Admin Initial Superuser Credentials
    FIRST_SUPERUSER_EMAIL: EmailStr = "admin@example.com"
    FIRST_SUPERUSER_PASSWORD: str = "AdminPassword123!"

    # Google Auth
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_IDS: List[str] = []

    # Email SMTP Settings (Primary Delivery)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 465
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAILS_FROM_EMAIL: str = ""
    EMAILS_FROM_NAME: str = "Lashara"

    # Resend HTTP API (Secondary / Fallback Delivery over HTTPS 443)
    RESEND_API_KEY: str = ""
    RESEND_FROM_EMAIL: str = ""

    # Gemini & AI Providers
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""

    # Cloudinary CDN
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    # Firebase Admin Service Account Credentials
    FIREBASE_CREDENTIALS_PATH: str = "firebase_credentials.json"
    FIREBASE_CREDENTIALS_JSON: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=True, extra="ignore"
    )

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        # Generate a secure random secret key in development if none is set in .env
        if not self.SECRET_KEY:
            import secrets
            self.SECRET_KEY = secrets.token_hex(32)

        # Synchronize DATABASE_URL if it was defaulted with a fallback password
        if not self.DATABASE_URL or ":change_me@" in self.DATABASE_URL:
            self.DATABASE_URL = f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

        # Extract password from DATABASE_URL if user provided a custom connection string (e.g. Supabase)
        if self.DATABASE_URL and "@" in self.DATABASE_URL and self.POSTGRES_PASSWORD == "change_me":
            try:
                user_pass_part = self.DATABASE_URL.split("@")[0]
                if ":" in user_pass_part:
                    parsed_pass = user_pass_part.split(":")[-1]
                    if parsed_pass:
                        self.POSTGRES_PASSWORD = parsed_pass
            except Exception:
                pass

        env = (self.ENVIRONMENT or "").strip().lower()
        if env in ["production", "prod"]:
            insecure_secret_keys = {
                "87a0f7c2d5e4b1a3c6d8e0f2a4b6c8d0e2f4a6b8c0d2e4f6a8b0c2d4e6f8a0b2",
                "secret",
                "change_me",
                "YOUR_SUPER_SECRET_KEY_CHANGE_THIS_IN_PRODUCTION",
            }
            sec_key = (self.SECRET_KEY or "").strip()
            if not sec_key or sec_key in insecure_secret_keys or len(sec_key) < 32:
                raise ValueError(
                    "PRODUCTION ERROR: A strong, unique SECRET_KEY (minimum 32 characters) must be explicitly configured in environment variables for production mode."
                )

            insecure_db_passwords = {"change_me", "password", "postgres", "123456", "admin"}
            db_pass = (self.POSTGRES_PASSWORD or "").strip()
            if not db_pass or db_pass in insecure_db_passwords:
                raise ValueError(
                    "PRODUCTION ERROR: A secure POSTGRES_PASSWORD must be explicitly configured in environment variables for production mode."
                )

            if self.DATABASE_URL and "@" in self.DATABASE_URL:
                for bad_pass in insecure_db_passwords:
                    if f":{bad_pass}@" in self.DATABASE_URL:
                        raise ValueError(
                            "PRODUCTION ERROR: DATABASE_URL contains an insecure default password in production mode."
                        )

            insecure_superuser_passwords = {"AdminPassword123!", "admin", "password", "change_me", "123456"}
            superuser_pass = (self.FIRST_SUPERUSER_PASSWORD or "").strip()
            if not superuser_pass or superuser_pass in insecure_superuser_passwords:
                raise ValueError(
                    "PRODUCTION ERROR: A secure FIRST_SUPERUSER_PASSWORD must be explicitly configured in environment variables for production mode."
                )

            has_rtdn_token = bool(self.GOOGLE_PLAY_RTDN_TOKEN and self.GOOGLE_PLAY_RTDN_TOKEN.strip())
            has_rtdn_audience = bool(self.GOOGLE_PLAY_RTDN_AUDIENCE and self.GOOGLE_PLAY_RTDN_AUDIENCE.strip())
            if not has_rtdn_token and not has_rtdn_audience:
                raise ValueError(
                    "PRODUCTION ERROR: GOOGLE_PLAY_RTDN_TOKEN must be explicitly configured in environment variables for production mode to prevent unauthenticated payment webhooks (or configure GOOGLE_PLAY_RTDN_AUDIENCE for Pub/Sub OIDC verification)."
                )

            if self.TRUST_ALL_PROXIES:
                raise ValueError(
                    "PRODUCTION ERROR: TRUST_ALL_PROXIES must be False in production mode to prevent client IP spoofing."
                )

        return self




settings = Settings()
