# Lashara — System Architecture Specification

> **Status:** VERIFIED FOR V1 RELEASE  
> **Target Version:** V1.0.0  
> **Last Updated:** August 24, 2026

---

## 1. High-Level System Architecture

Lashara is structured as a decoupled multi-tier system with strict trust boundaries.

```mermaid
graph TD
    subgraph Clients["Client Layer"]
        Flutter["Flutter Mobile App<br/>(iOS & Android / Riverpod / Dio)"]
        AdminWeb["Admin Operator Vault<br/>(Next.js 15 / TypeScript)"]
    end

    subgraph Edge["Gateway & Edge Security"]
        Nginx["Reverse Proxy / SSL"]
        IPGuard["IP Defense & Rate Limiter<br/>(SlowAPI / BannedIP DB)"]
    end

    subgraph Backend["FastAPI Backend (Async Core)"]
        Router["API Router (/api/v1)"]
        AuthCtx["Auth Context Dependency<br/>(JWT / Guest / Admin)"]
        
        subgraph Services["Core Application Services"]
            AIGateway["Multi-Provider AI Gateway<br/>(Cost Accounting & Fallback)"]
            PaymentSvc["Payment & Entitlement Service<br/>(Webhook / Reconcile)"]
            FCMSvc["FCM Notification Service<br/>(Campaigns & Device Tokens)"]
            AuditSvc["Audit & Telemetry Service"]
        end
    end

    subgraph Storage["Persistence & Caching"]
        Postgres[(PostgreSQL 17 DB<br/>Alembic Revision 027)]
    end

    subgraph External["External Cloud Services"]
        Gemini["Google Gemini API<br/>(Primary LLM)"]
        OpenAI["OpenAI API<br/>(Fallback LLM)"]
        RevenueCat["RevenueCat Billing Server"]
        FCM["Firebase Cloud Messaging"]
    end

    Flutter -->|HTTPS REST / WSS| Nginx
    AdminWeb -->|HTTPS REST| Nginx
    Nginx --> IPGuard
    IPGuard --> Router
    Router --> AuthCtx
    AuthCtx --> Services
    
    Services --> Postgres
    AIGateway -->|API Key Auth| Gemini
    AIGateway -->|API Key Auth| OpenAI
    PaymentSvc <---|Authenticated Webhook| RevenueCat
    FCMSvc --> FCM
    Flutter -.->|Purchases SDK| RevenueCat
```

---

## 2. Trust Boundaries & Security Model

1. **Client Trust Level: Untrusted**
   - The Flutter mobile client and Admin browser frontend are completely untrusted.
   - All authorization, VIP entitlement, and quotas are computed and enforced server-side.
   - Flutter cannot self-grant VIP status, override LLM model selection, or manipulate token balances.

2. **AI Provider Isolation**
   - AI APIs (Gemini, OpenAI) are accessed **exclusively** by the FastAPI backend using server-side API keys in `backend/.env`.
   - Client requests cannot pass arbitrary temperature, max token limits, or custom system preambles.

3. **Payment & VIP Entitlement Boundary**
   - **RevenueCat** is the authoritative source for store receipt verification.
   - **FastAPI Database (`users.is_premium`, `users.premium_until`, `payment_transactions`)** is the authoritative source for VIP feature access.
   - Webhook requests from RevenueCat require `Authorization: Bearer <REVENUECAT_WEBHOOK_SECRET>` and product SKU whitelisting.
   - Direct client sync (`/api/v1/payments/sync`) performs safe reconciliation only against pre-existing server-verified transactions.

---

## 3. Flutter Mobile Architecture (`lashara/`)

The mobile client adheres to clean **MVVM + Repository + Riverpod** architecture:

```text
lashara/lib/
├── config/             # Theme tokens, palette, GoRouter configuration
├── core/
│   ├── constant/       # API endpoints, asset paths, shared constants
│   ├── failure/        # Either<Failure, T> error handling models
│   ├── models/         # Shared domain models (User, Token, Character, etc.)
│   ├── network/        # Dio client, AuthInterceptor, LoggerInterceptor
│   ├── providers/      # Core Riverpod providers (currentUserProvider, dioClientProvider)
│   ├── services/       # RevenueCatService, PushNotificationService, WebSocketService
│   ├── storage/        # AuthStorage (FlutterSecureStorage)
│   └── widgets/        # Glassmorphic UI components, dialogs, toasts
└── features/           # Feature slices (auth, splash, home, chats, premium, profile, favorites, create)
    ├── models/         # Feature-specific DTOs
    ├── pages/          # Flutter UI View widgets
    ├── repositories/   # Dio network integration layer
    └── viewmodels/     # Riverpod AsyncNotifier StateHolders
```

### Key Architectural Rules in Flutter
- **Strictly Riverpod**: State management uses `AsyncNotifierProvider` and `autoDispose`. No GetX, Provider, or Bloc.
- **Dio Client Interceptor**: `AuthInterceptor` automatically injects Bearer JWT access tokens or `X-Guest-Token`, and transparently handles token refresh on HTTP 401.
- **Secure Token Storage**: Access, refresh, and guest tokens are stored in hardware-backed `FlutterSecureStorage`.
- **Zero Local Quotas**: Energy balances and VIP states are fetched from `/api/v1/auth/me` and `/api/v1/ads/quota-status`.

---

## 4. FastAPI Backend Architecture (`backend/`)

### Router & Dependency Injection Layer
- **`get_current_auth_context`**: Resolves the calling actor into an `AuthContext` with flags for `is_authenticated`, `is_guest`, `is_admin`, `user_id`, and `role_tier`.
- **Row-Level Locking**: Concurrent quota deductions and message reservations use PostgreSQL `with_for_update()` to prevent race conditions.
- **Idempotency Engine**: Critical endpoints accept client-generated `idempotency_key` (or UUID message IDs) to prevent duplicate AI generations and duplicate transactions.

### Multi-Provider AI Gateway
```mermaid
flowchart TD
    Req[Incoming Chat Request] --> KillSwitch{AI Kill Switch Active?}
    KillSwitch -- Yes --> Err503[Return HTTP 503 Kill Switch Active]
    KillSwitch -- No --> CapacityCheck{Global AI Daily Budget Exceeded?}
    CapacityCheck -- Yes --> Err429[Return HTTP 429 Daily Capacity Exceeded]
    CapacityCheck -- No --> UserQuota{User Energy Available?}
    UserQuota -- No --> ErrQuota[Return HTTP 403 Energy Depleted]
    UserQuota -- Yes --> ReserveQuota[Atomically Deduct 1 Energy & Reserve]
    ReserveQuota --> CallGemini[Call Google Gemini 2.5 Flash]
    CallGemini -- Success --> StreamResponse[Stream Tokens to WebSocket / REST]
    CallGemini -- Failure/429/Timeout --> FallbackOpenAI[Dynamic Fallback to OpenAI GPT-4o-mini]
    FallbackOpenAI -- Success --> StreamResponse
    FallbackOpenAI -- Failure --> RevertQuota[Revert Reserved Energy & Return 503]
```

---

## 5. Admin Operator Vault (`admin/`)

The Admin Control Panel is built with **Next.js 15 App Router** and TypeScript:
- **Real-Time Telemetry**: Real-time aggregation of active users, guest conversion funnels, chat volume, and provider token expenditure.
- **Configuration & Security Vault**: Remote runtime configuration management, IP banning (`/admin/ip-defense/ban`), and global AI kill-switch controls.
- **Character Moderation Queue**: Character approval and rejection workflow with pre-built rejection templates and email notifications.
- **Revenue & Subscription Analytics**: RevenueCat webhook event monitor, user tier inspection, and CSV export capabilities.
