# Feature Specification — Chat & Real-Time Streaming System

---

## 1. REST Chat vs WebSocket Streaming

1. **REST Chat (`POST /api/v1/conversations/{id}/messages`)**:
   - Synchronous HTTP endpoint.
   - Enforces client-provided `idempotency_key` (stored in `messages.idempotency_key`) to prevent double-messaging.

2. **WebSocket Streaming (`WS /api/v1/ws/conversations/{id}?token=<jwt>`)**:
   - Asynchronous real-time token-by-token streaming response.
   - Authenticates via query parameter `?token=...`.
   - Emits structured JSON events:
     - `{"type": "chunk", "content": "Hello"}`
     - `{"type": "done", "message_id": "...", "tokens_used": 15}`
     - `{"type": "error", "content": "Error details"}`

---

## 2. Multi-Provider AI Gateway & Fallbacks

- Primary Provider: **Google Gemini** (`gemini-1.5-flash` / `gemini-1.5-pro`).
- Secondary Provider: **OpenAI** (`gpt-4o` / `gpt-4o-mini`).
- Remote Kill-Switch: Admin can trigger `ai_kill_switch_enabled = True` in `app_configs` table to instantly halt AI generations during maintenance.
