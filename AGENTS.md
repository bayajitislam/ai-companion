# Lashara — AI Engineering Constitution & Operational Rules

## Authority Order
1. Source Code (`backend/`, `admin/`, `mobile/`)
2. Database Models and Migrations (`backend/app/models/`, `backend/alembic/versions/`)
3. API Routes and Schemas (`backend/app/api/`, `backend/app/schemas/`)
4. Current Test Suite (`backend/tests/`)
5. Current Admin Implementation (`admin/`)
6. Documentation (`docs/PROJECT_STATE.md`, `docs/ARCHITECTURE.md`, `README.md`)
7. Historical Specifications (`docs/archive/`)

---

## Mandatory AI Agent Rules

1. **Read Core Files First**: Before starting any task, read [`README.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/README.md), [`AGENTS.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/AGENTS.md), and [`docs/PROJECT_STATE.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/PROJECT_STATE.md).
2. **Inspect Existing Code**: Always inspect existing implementation files before creating new abstractions, helper functions, or services.
3. **FastAPI is Source of Truth**: FastAPI is the sole source of truth for business logic, permissions, and authorization. Never trust client-side validation alone.
4. **Gemini & AI Isolation**: Gemini AI (and external LLM providers) are called ONLY by FastAPI backend. Never call AI APIs directly from Flutter or Next.js.
5. **No Secret Exposure**: Provider credentials, secret keys, JWT secrets, and database credentials must remain strictly server-side in `.env` configuration.
6. **Flutter Architectural Rules**:
   - Flutter uses MVVM + Repository pattern with **Riverpod** for state management and DI.
   - Strictly **NO GetX**, **NO Provider package**, **NO Bloc/Cubit**.
   - UI widgets must never make raw HTTP calls; consume repositories and Riverpod providers instead.
7. **Idempotency Enforcement**: Pass client-generated `idempotency_key` or `X-Idempotency-Key` headers on message/payment requests to prevent duplicate processing.
8. **Never Treat Archived Docs as Current**: Files in `docs/archive/` are historical artifacts. Refer to `docs/PROJECT_STATE.md` for current state.
9. **Simplicity First**: Prefer simple, production-quality solutions. Do not over-engineer or add third-party libraries without explicit justification.
10. **Preserve Application Scopes**: Keep Flutter (`mobile/`), FastAPI (`backend/`), and Next.js (`admin/`) separate applications.
11. **Database Schema Integrity**: Use Alembic migrations for all database schema changes. Never modify production tables manually.
12. **Audit Logging & Telemetry**: Maintain audit logging (`AuditLogService`) for all admin mutations and record system errors (`SystemErrorLog`) in FastAPI.
13. **Do Not Swallowing Errors**: Handle exceptions explicitly. Return consistent RFC 7807 formatted error payloads (`detail`, `error_code`).
14. **Keep Backward Compatibility**: Maintain API contracts backward-compatible where practical.
15. **No Placeholders in Production**: Avoid dummy data in production endpoints or UI components. Connect to live APIs.
16. **Execute Tests**: Run unit and integration tests after making changes to verify contracts.
17. **Document Behavior Changes**: Update `docs/PROJECT_STATE.md` and related docs whenever verified project state or behavior changes.
18. **Do Not Implement Unapproved Features**: Do not implement V2 or future-version features unless explicitly requested by the user.
19. **Report Documentation Conflicts**: If documentation conflicts with actual code, log the discrepancy in `docs/DOCUMENTATION_CONFLICTS.md`.
20. **Preserve Code Structure**: Maintain existing formatting, linting rules, and directory structures.
