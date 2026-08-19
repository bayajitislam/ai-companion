# ADR-004: Token-by-Token WebSocket Real-Time Chat Streaming

- **Status**: ACCEPTED
- **Context**: REST polling for AI streaming responses introduces latency and poor UX.
- **Decision**: Implement WebSocket endpoint `/api/v1/ws/conversations/{id}` with JWT authentication via query string `?token=...`.
- **Consequences**: Provides low-latency token streaming to Flutter mobile clients.
