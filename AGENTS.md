# AI Engineering Constitution

1. Read the relevant README and AGENTS.md before changing code.
2. Inspect existing code before adding abstractions.
3. Prefer the simplest production-quality solution.
4. Do not over-engineer or introduce libraries without a reason.
5. Do not change established architecture without explaining why.
6. Do not implement future-version features unless explicitly requested.
7. Flutter, FastAPI and Next.js remain separate applications.
8. FastAPI is the source of truth for business logic and authorization.
9. Never expose secrets or provider API keys to clients.
10. Never trust client-side authorization.
11. Validate external input and handle errors consistently.
12. Use database migrations for schema changes.
13. Add tests for important business and security logic.
14. Keep API contracts backward-compatible where practical.
15. Update documentation when architecture or behavior changes.

## AI
- Gemini is called only by FastAPI.
- Provider credentials remain server-side.
- Isolate provider-specific code behind a backend service boundary.
- Track enough usage metadata to estimate AI cost.
- Treat AI output as untrusted generated content.
- Provide response reporting and appropriate server-side safety controls.

## Security
- Never store plaintext passwords.
- Prefer Argon2id for password hashing where practical.
- Protect authenticated endpoints and enforce roles server-side.
- Rate-limit expensive/abuse-prone endpoints.
- Never log passwords, tokens or API keys.
- Keep secrets out of source control.

## V1 Monetization
AdMob is allowed in V1. Flutter integrates the SDK; backend/admin controls safe remote configuration such as ad enable/disable. Do not make ads dominate chat.

## Change Protocol
For a large architectural change: explain current approach -> problem -> smallest reasonable change -> update decision docs -> implement.

**Future-compatible does NOT mean future-built.**
