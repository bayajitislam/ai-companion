# Lashara — API Contract Specification (`/api/v1`)

---

## 1. Authentication & Users (`/api/v1/auth`, `/api/v1/me`)

| Method | Endpoint Path | Auth Required | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | None | Register new account with Argon2id password hashing and optional `signup_guest_session_id` |
| `POST` | `/api/v1/auth/login` | None | Authenticate email/password via Argon2id, return access & refresh JWT tokens |
| `POST` | `/api/v1/auth/google` | None | Google 1-Tap OAuth ID token authentication (enforces strict client audience, accounts.google.com issuer, and verified email) |
| `POST` | `/api/v1/auth/refresh` | Refresh Token | Refresh expired access token |
| `GET` | `/api/v1/me` | Bearer Token | Fetch current authenticated user profile |
| `PATCH` | `/api/v1/me` | Bearer Token | Update user profile |
| `DELETE` | `/api/v1/me` | Bearer Token | Permanently delete user account |

---

## 2. Guest Session System (`/api/v1/guest`)

| Method | Endpoint Path | Auth Required | Description |
|---|---|---|---|
| `POST` | `/api/v1/guest/session` | None | Get or create a guest session token (`guest_token_hash`) |
| `GET` | `/api/v1/guest/session` | `X-Guest-Token` | Get current guest session limit status |
| `POST` | `/api/v1/guest/chat` | Body/Header Token | Send trial message to featured waifu; returns `GuestChatResponse` with `reply` containing generated AI content (`AIGatewayService.content`) |

---

## 3. Characters (`/api/v1/characters`)

| Method | Endpoint Path | Auth Required | Description |
|---|---|---|---|
| `GET` | `/api/v1/characters` | Optional | Fetch character list with access state (`GUEST_ALLOWED`, `LOGIN_REQUIRED`, `VIP_REQUIRED`) |
| `GET` | `/api/v1/characters/featured` | None | Fetch active featured guest waifu character |
| `GET` | `/api/v1/characters/{id}` | Optional | Fetch specific character details |
| `POST` | `/api/v1/characters` | Bearer Token | Create new custom AI character |

---

## 4. Conversations & Chat (`/api/v1/conversations`, `/api/v1/ws`)

| Method | Endpoint Path | Auth Required | Description |
|---|---|---|---|
| `GET` | `/api/v1/conversations` | Bearer Token | List active user conversations |
| `POST` | `/api/v1/conversations` | Bearer Token | Start new conversation with character |
| `GET` | `/api/v1/conversations/{id}/messages` | Bearer Token | Get conversation message history |
| `POST` | `/api/v1/conversations/{id}/messages` | Bearer Token | Send REST chat message (with `idempotency_key`) |
| `WS` | `/api/v1/ws/conversations/{id}` | `?token=JWT` | Real-time WebSocket token streaming chat |

---

## 5. System Configuration & Admin (`/api/v1/config`, `/api/v1/admin`)

| Method | Endpoint Path | Auth Required | Description |
|---|---|---|---|
| `GET` | `/api/v1/config/app` | None / Public | Get client remote app config (ad frequency, kill switch, guest limit) |
| `GET` | `/api/v1/admin/dashboard` | Superuser | Telemetry overview, model billing breakdown, user totals |
| `GET` | `/api/v1/admin/users` | Superuser | User vault account manager |
| `POST` | `/api/v1/admin/ip-defense/ban` | Superuser | Ban client IP address |
| `GET` | `/api/v1/admin/audit-logs` | Superuser | Query system administrative audit trail |
| `GET` | `/api/v1/admin/system-errors` | Superuser | Query backend error log telemetry |
