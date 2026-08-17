# Security

- Support Google sign-in and email/password securely.
- Never store plaintext passwords; prefer Argon2id where practical.
- Enforce authorization in FastAPI.
- Admin permissions are checked server-side.
- Keep Gemini/database/auth secrets out of source code.
- Rate-limit login, chat and expensive AI operations.
- Do not log passwords, access tokens or API keys.
- Treat AI output as untrusted generated content.
- Provide user reporting.
- Implement real account deletion and document retention behavior.
