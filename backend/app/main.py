import logging
import os
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.ip_guard import IPGuardMiddleware
from app.core.rate_limit import limiter

from contextlib import asynccontextmanager

logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        from sqlalchemy import text
        from app.db.session import AsyncSessionLocal
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        logger.info("Database connection pool pre-warmed successfully.")
    except Exception as e:
        logger.warning(f"Database pre-warm warning: {e}")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


from fastapi.exceptions import RequestValidationError

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    if errors:
        error = errors[0]
        loc = error.get("loc", [])
        field = " ".join([str(x) for x in loc if x != "body"]).replace("_", " ")
        msg_type = error.get("type", "")
        msg = error.get("msg", "")

        field_display = field.title() if field else "Field"

        if "email" in field.lower() and ("email" in msg.lower() or "value_error" in msg_type):
            detail = "Please enter a valid email address."
        elif msg_type == "missing" or "field required" in msg.lower():
            detail = f"{field_display} is required."
        elif msg_type == "string_too_short" or "too short" in msg.lower():
            ctx = error.get("ctx", {})
            min_length = ctx.get("min_length", 8)
            detail = f"{field_display} must be at least {min_length} characters."
        elif "value is not a valid" in msg.lower():
            detail = f"Please enter a valid {field}."
        else:
            detail = msg.capitalize()
    else:
        detail = "Please check your inputs and try again."

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": detail},
    )


@app.exception_handler(Exception)
async def global_unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled Exception on {request.method} {request.url.path}: {exc}")
    try:
        from app.db.session import AsyncSessionLocal
        from app.services.telemetry import log_system_error
        async with AsyncSessionLocal() as session:
            await log_system_error(
                db=session,
                error_type="system_crash",
                severity="critical",
                source=f"{request.method} {request.url.path}",
                message=f"{exc.__class__.__name__}: {str(exc)}",
            )
    except Exception as log_err:
        logger.error(f"Failed to persist exception log: {log_err}")

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal server error occurred. Please try again later."},
    )


from starlette.middleware.base import BaseHTTPMiddleware


class UnifiedContentTypeMiddleware(BaseHTTPMiddleware):
    """Middleware that transparently converts multipart/form-data and application/x-www-form-urlencoded request bodies to JSON for Pydantic endpoints."""
    async def dispatch(self, request: Request, call_next):
        content_type = request.headers.get("content-type", "")
        # Exclude file upload routes (e.g. /uploads) so Starlette preserves raw UploadFile objects for FastAPI
        if (
            request.method in ("POST", "PUT", "PATCH")
            and not request.url.path.startswith(f"{settings.API_V1_STR}/uploads")
            and ("multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type)
        ):
            try:
                form_data = await request.form()
                json_data = {}
                for key, value in form_data.items():
                    if isinstance(value, str):
                        val_str = value.strip()
                        if val_str.lower() == "true":
                            json_data[key] = True
                        elif val_str.lower() == "false":
                            json_data[key] = False
                        elif val_str.isdigit():
                            json_data[key] = int(val_str)
                        else:
                            json_data[key] = val_str
                    else:
                        json_data[key] = value

                async def custom_json():
                    return json_data

                request.json = custom_json
            except Exception as e:
                logger.warning(f"UnifiedContentTypeMiddleware form parse exception: {e}")

        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Inject standard production HTTP security headers on all responses."""
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        if settings.ENVIRONMENT.lower() in ["production", "prod"]:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


class RequestBodyLimitMiddleware(BaseHTTPMiddleware):
    """Enforce a strict maximum HTTP request payload size (10 MB) to prevent denial-of-service memory exhaustion."""
    MAX_BODY_BYTES = 10 * 1024 * 1024  # 10 MB

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > self.MAX_BODY_BYTES:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": "Request payload exceeds maximum allowed size of 10MB."},
                    )
            except ValueError:
                pass
        return await call_next(request)


app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestBodyLimitMiddleware)
app.add_middleware(UnifiedContentTypeMiddleware)
# Add IP Guard Security Middleware
app.add_middleware(IPGuardMiddleware)

# Mount local upload directory for static avatar serving fallback
uploads_dir = os.path.join(os.getcwd(), "uploads")
os.makedirs(uploads_dir, exist_ok=True)
app.mount("/static/uploads", StaticFiles(directory=uploads_dir), name="uploads")

cors_origins = [str(origin).rstrip("/") for origin in settings.BACKEND_CORS_ORIGINS] if settings.BACKEND_CORS_ORIGINS else []

default_origins = [
    "https://admin.lashara.lotsofnetwork.com",
    "https://lashara.lotsofnetwork.com",
    "http://localhost:3000",
    "http://localhost:8000",
]
for origin in default_origins:
    if origin not in cors_origins:
        cors_origins.append(origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins if "*" not in cors_origins else ["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "Content-Range"],
)


app.include_router(api_router, prefix=settings.API_V1_STR)


def custom_openapi():
    """Globally expand OpenAPI schema so all request body endpoints support JSON, Form, and Multipart options in Swagger UI with interactive input fields."""
    if app.openapi_schema:
        return app.openapi_schema

    from fastapi.openapi.utils import get_openapi
    openapi_schema = get_openapi(
        title=settings.PROJECT_NAME,
        version="1.0.0",
        description=f"API documentation for {settings.PROJECT_NAME}",
        routes=app.routes,
    )

    components = openapi_schema.get("components", {})
    schemas = components.get("schemas", {})

    def inline_form_schema(schema_obj):
        if not isinstance(schema_obj, dict):
            return schema_obj
        target = schema_obj
        if "schema" in schema_obj:
            target = schema_obj["schema"]
        
        # Unwrap optional anyOf / oneOf schema references (e.g. Optional[GuestSessionCreate])
        if "anyOf" in target or "oneOf" in target:
            union_list = target.get("anyOf") or target.get("oneOf") or []
            for item in union_list:
                if isinstance(item, dict) and "$ref" in item:
                    target = item
                    break

        if "$ref" in target:
            model_name = target["$ref"].split("/")[-1]
            target = schemas.get(model_name, target)
        
        return {
            "schema": {
                "type": "object",
                "properties": target.get("properties", {}),
                "required": target.get("required", []),
            }
        }

    paths = openapi_schema.get("paths", {})
    for path, methods in paths.items():
        for method, operation in methods.items():
            if isinstance(operation, dict) and "requestBody" in operation:
                req_body = operation["requestBody"]
                content = req_body.get("content", {})
                if "application/json" in content:
                    json_entry = content["application/json"]
                    form_schema = inline_form_schema(json_entry)
                    if "application/x-www-form-urlencoded" not in content:
                        content["application/x-www-form-urlencoded"] = form_schema
                    if "multipart/form-data" not in content:
                        content["multipart/form-data"] = form_schema

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


@app.api_route("/", methods=["GET", "HEAD"])
@app.api_route("/health", methods=["GET", "HEAD"])
@app.api_route("/healthz", methods=["GET", "HEAD"])
async def root():
    return {
        "status": "healthy",
        "message": f"Welcome to {settings.PROJECT_NAME}",
        "docs": "/docs",
        "health": f"{settings.API_V1_STR}/health",
    }
