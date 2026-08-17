# FastAPI Engineering Rules

## Stack
- Python
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- Alembic
- PostgreSQL
- pytest

## Suggested Structure
```text
app/
  api/
  core/
  models/
  schemas/
  services/
  repositories/
  integrations/
  main.py
```

## Rules
1. Routes handle HTTP concerns; business logic belongs in services.
2. Keep SQLAlchemy models separate from Pydantic API schemas.
3. Use SQLAlchemy 2.x patterns.
4. Every schema change requires an Alembic migration.
5. Never manually modify production schema.
6. Never store plaintext passwords; prefer Argon2id where practical.
7. Enforce authorization server-side.
8. Gemini calls belong in an AI integration/service layer.
9. Never expose provider credentials.
10. Validate all external input.
11. Return safe, consistent API errors.
12. Rate-limit expensive/abuse-prone operations.
13. Track AI usage/cost metadata.
14. Avoid unnecessary repository/service abstractions.
15. Use dependency injection for DB/auth/config.
16. Test important business/security logic.
17. Do not implement future-version features during V1.
