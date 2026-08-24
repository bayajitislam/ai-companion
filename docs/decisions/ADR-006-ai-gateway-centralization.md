# ADR-006: Centralized Multi-Provider AI Gateway & Quota Reservation

## Status
Accepted (V1.0)

## Context
AI chat generation entails significant token costs and provider rate limit risks. Allowing clients to directly call AI APIs or choose model parameters exposes the system to prompt injection, cost abuse, and quota bypasses.

## Decision
1. **Server-Side Isolation**: All LLM calls are routed through `AIGatewayService` inside FastAPI. No AI provider SDKs or API keys exist in Flutter or Admin frontends.
2. **Dynamic Multi-Provider Fallback**: Google Gemini 2.5 Flash operates as primary provider; automatic fallback to OpenAI GPT-4o-mini occurs on timeout, HTTP 429, or 5xx server errors.
3. **Atomic Quota Reservation**: User energy/quota is reserved with PostgreSQL row-level locking (`with_for_update`) prior to initiating external LLM calls. If the call fails, reserved quota is rolled back.
4. **Safety & Kill Switch**: System prompt preambles and parameters (`temperature`, `max_tokens`) are server-controlled. Emergency AI kill switch and daily global cost caps prevent runaway platform bills.

## Consequences
- Guaranteed quota integrity even under rapid concurrent requests.
- Zero client-side API key leakage.
