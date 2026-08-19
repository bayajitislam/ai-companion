# ADR-001: FastAPI as Sole Source of Truth for Business Logic & Authorization

- **Status**: ACCEPTED
- **Context**: Multiple client applications (Flutter mobile app, Next.js admin dashboard) consume system APIs.
- **Decision**: FastAPI is the sole source of truth for all business logic, permission evaluation, guest limits, character access rules, and AI provider calls. Clients MUST NOT execute business logic or contact external AI APIs directly.
- **Consequences**: Ensures uniform security, rate limiting, audit logging, and authorization server-side.
