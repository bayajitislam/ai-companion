# Database

PostgreSQL + SQLAlchemy 2.x + Alembic.

## Initial Domains
- users
- characters
- conversations
- messages
- memories
- reports
- usage/events
- app/configuration

Do not blindly create a speculative 30-table schema. Design exact tables when implementing each feature.

## Rules
- Use a consistent stable ID strategy.
- Use timestamps where useful.
- Add intentional foreign keys/indexes.
- Never store plaintext passwords.
- Every schema change requires an Alembic migration.
- Document deletion/retention behavior.

Track AI usage metadata such as user, model/provider, timestamp, token usage when available and estimated cost.
