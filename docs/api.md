# API Contract

FastAPI is the authoritative API. Clients communicate over HTTPS.

## Conventions
- Version APIs with `/api/v1/...`
- JSON request/response for normal APIs
- Pydantic validation
- Consistent safe error responses
- Server-side authentication and authorization

## Initial Groups
- `/api/v1/auth/...`
- `/api/v1/characters`
- `/api/v1/conversations`
- `/api/v1/reports`
- `/api/v1/me`
- `/api/v1/config`
- `/api/v1/admin/...`

Add endpoints only when required by an actual V1 feature.
