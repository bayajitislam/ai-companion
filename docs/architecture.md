# Architecture

```text
Flutter Mobile ----HTTPS----> FastAPI ----> PostgreSQL
                                  |
                                  +-------> Gemini

Next.js Admin ----HTTPS-------> FastAPI
```

## Responsibilities

### Flutter
UI, local presentation state, navigation, secure client storage, API communication and AdMob SDK.

### FastAPI
Authentication/session verification, authorization, business logic, character/chat/memory logic, Gemini integration, usage/cost tracking, rate limiting and admin APIs.

### PostgreSQL
Application source of truth.

### Gemini
External AI provider, accessed only through FastAPI.

### Next.js
Admin UI only. It must use FastAPI APIs and never directly access PostgreSQL.

## Architecture Style
Use a **modular monolith** for V1. Do not use microservices.

## Backend Shape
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
Use repositories only when useful; avoid needless abstractions.

## Flutter Shape
```text
lib/
  core/
  features/
    auth/
    characters/
    chat/
    settings/
```

## Future Compatibility
Keep AI provider integration behind a backend service boundary. Do not build multi-provider infrastructure in V1.
