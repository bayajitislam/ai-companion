# Lashara — Complete API Contract Specification (`/api/v1`)

> **Target Version:** V1.0.0  
> **Base URL (Local/Dev):** `http://localhost:8000/api/v1`  
> **WebSocket URL:** `ws://localhost:8000/api/v1/ws`

---

## 1. System Health & Probes (`/api/v1/health`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/health` | None | Basic health check returning status `healthy` |
| `GET` | `/api/v1/health/live` | None | Liveness probe for container orchestrators |
| `GET` | `/api/v1/health/ready` | None | Readiness probe verifying PostgreSQL connection and Redis availability |

---

## 2. Authentication & Sessions (`/api/v1/auth`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | None | Register new user. Accepts `email`, `password`, `full_name`, and optional `guest_token` to convert guest session. Returns 201 Created and dispatches 6-digit OTP email. |
| `POST` | `/api/v1/auth/login` | None | Authenticate credentials via Argon2id. Returns `access_token` and `refresh_token`. |
| `POST` | `/api/v1/auth/google` | None | Google 1-Tap OAuth ID Token login. Accepts `id_token` and optional `guest_token`. |
| `POST` | `/api/v1/auth/refresh` | Refresh Token | Exchange refresh token for new access and refresh tokens. |
| `POST` | `/api/v1/auth/request-otp` | None | Request OTP verification email (enforces anti-enumeration). |
| `POST` | `/api/v1/auth/verify-otp` | None | Verify 6-digit OTP code and return active session tokens. |
| `POST` | `/api/v1/auth/forgot-password` | None | Request password reset code via email. |
| `POST` | `/api/v1/auth/reset-password` | None | Submit reset OTP code and new password. |
| `GET` | `/api/v1/auth/me` | Bearer / Guest | Fetch current profile info, VIP status, and energy limits. |
| `PUT` | `/api/v1/auth/me` | Bearer Token | Update profile `full_name` and `avatar_url`. |

---

## 3. Current User Profile & Management (`/api/v1/me`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/me` | Bearer Token | Fetch authenticated user profile details. |
| `PUT` | `/api/v1/me` | Bearer Token | Update user profile. |
| `DELETE` | `/api/v1/me` | Bearer Token | Schedule account deletion (30-day grace period, marks `is_active=False`, `deletion_requested_at=now`). |
| `POST` | `/api/v1/me/device-token` | Bearer / Guest | Register FCM device token and push preference (disassociates from previous users). |
| `DELETE` | `/api/v1/me/device-token` | Bearer Token | Unregister and clear device FCM token on user logout. |

---

## 4. Guest Session & Trial System (`/api/v1/guest`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/guest/session` | None | Create or retrieve an anonymous guest session token using `device_uuid`. |
| `GET` | `/api/v1/guest/session` | `X-Guest-Token` | Get remaining guest trial energy and quota status. |
| `POST` | `/api/v1/guest/chat` | `X-Guest-Token` / Bearer | Send instant trial message to featured character. Returns `reply` string. |
| `POST` | `/api/v1/guest/analytics` | `X-Guest-Token` / None | Record guest funnel telemetry events (`PAGE_VIEW`, `FEATURED_CLICK`, `CHAT_START`, `GATE_SHOWN`, `SIGNUP_CLICK`). |

---

## 5. Characters Catalog (`/api/v1/characters`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/characters` | Optional Bearer | List public approved characters with access tiers (`GUEST_ALLOWED`, `LOGIN_REQUIRED`, `VIP_REQUIRED`). |
| `GET` | `/api/v1/characters/featured` | None | Fetch the current featured guest trial companion. |
| `GET` | `/api/v1/characters/categories` | None | List character categories and tags. |
| `GET` | `/api/v1/characters/{id}` | Optional Bearer | Fetch specific character details, greeting message, and voice avatar. |
| `POST` | `/api/v1/characters` | Bearer Token | Create custom character (submits to moderation approval queue). |
| `GET` | `/api/v1/characters/user/list` | Bearer Token | List characters created by the authenticated user. |
| `POST` | `/api/v1/characters/{id}/toggle-favorite`| Bearer Token | Add or remove character from user favorites list. |
| `GET` | `/api/v1/characters/{id}/is-favorited` | Bearer Token | Check if character is favorited by current user. |

---

## 6. Conversations & AI Chat (`/api/v1/conversations`, `/api/v1/ws`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/conversations` | Bearer / Guest | List user conversation threads with characters. |
| `POST` | `/api/v1/conversations` | Bearer / Guest | Start new conversation session with a character. |
| `GET` | `/api/v1/conversations/{id}/messages` | Bearer / Guest | Get paginated chat history for conversation. |
| `POST` | `/api/v1/conversations/{id}/messages` | Bearer / Guest | Send chat message via REST (supports `idempotency_key`). |
| `GET` | `/api/v1/conversations/{id}/stream` | Bearer / Guest | Server-Sent Events (SSE) streaming chat endpoint. |
| `WS` | `/api/v1/ws/conversations/{id}` | `?token=JWT` | Full-duplex WebSocket real-time token streaming chat. |

### WebSocket Frame Specification
- **Client Frame**: `{"content": "Hello!"}`
- **Server Stream Frame**: `{"type": "chunk", "content": "Hi ", "message_id": "uuid"}`
- **Server Done Frame**: `{"type": "done", "tokens_used": 18, "message_id": "uuid"}`
- **Server Error Frame**: `{"type": "error", "message": "Energy limit reached."}`

---

## 7. Payments & Subscriptions (`/api/v1/payments`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/payments/revenuecat/webhook` | Webhook Secret | Authoritative RevenueCat webhook receiver for `INITIAL_PURCHASE`, `RENEWAL`, `CANCELLATION`, `EXPIRATION`, `REFUND`, and `BILLING_ISSUE`. |
| `GET` | `/api/v1/payments/subscription-status` | Bearer Token | Query current user VIP status, active tier, and `premium_until` timestamp. |
| `POST` | `/api/v1/payments/sync` | Bearer Token | Reconcile purchase against server-verified `PaymentTransaction` records. |

---

## 8. Ads & Quotas (`/api/v1/ads`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/ads/quota-status` | Bearer / Guest | Returns remaining energy, daily quota limit, and rewarded ads available today. |
| `POST` | `/api/v1/ads/claim-reward` | Bearer Token | Claim +5 bonus chat energy after watching an AdMob rewarded video ad. |

---

## 9. System Configuration (`/api/v1/config`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/config/app` | Public / None | Retrieve client runtime settings (interstitial ad frequency, free daily message limit, emergency kill switch status). |

---

## 10. File Uploads (`/api/v1/uploads`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/uploads/avatar` | Bearer Token | Upload profile avatar image (validates MIME type and max size). |

---

## 11. Reports & Feedback (`/api/v1/reports`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/reports` | Bearer / Guest | Report inappropriate character content or message output. |

---

## 12. Push Notifications (`/api/v1/notifications`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/notifications/{id}/click` | Public / None | Log notification tap and click telemetry. |

---

## 13. Admin Operator Vault (`/api/v1/admin`)

*All admin endpoints strictly require `is_superuser=True` authorization.*

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/admin/dashboard` | Real-time user metrics, funnel conversion stats, AI provider cost breakdowns. |
| `GET` | `/api/v1/admin/users` | Paginated user management table with tier upgrades and status toggles. |
| `GET` | `/api/v1/admin/config` | Read remote `.env` environment variables and system config. |
| `PUT` | `/api/v1/admin/config` | Update system configuration and runtime parameters. |
| `GET` | `/api/v1/admin/config/env-status` | Inspect configured status of server secrets as safe booleans. |
| `GET` | `/api/v1/admin/characters/pending` | Character moderation queue awaiting review. |
| `POST` | `/api/v1/admin/characters/{id}/approve`| Approve custom character for public catalog. |
| `POST` | `/api/v1/admin/characters/{id}/reject` | Reject custom character with reason notes. |
| `GET` | `/api/v1/admin/ip-defense` | List active banned IP addresses. |
| `POST` | `/api/v1/admin/ip-defense/ban` | Add IP address to permanent blacklist. |
| `DELETE` | `/api/v1/admin/ip-defense/{id}` | Remove IP address from blacklist. |
| `GET` | `/api/v1/admin/audit-logs` | Query administrative mutation audit logs. |
| `GET` | `/api/v1/admin/system-errors` | Query system error logs and exception telemetry. |
| `POST` | `/api/v1/admin/notifications/broadcast`| Broadcast push notification campaign to all registered users. |
| `POST` | `/api/v1/admin/notifications/send-test` | Send test push notification to a specific user email. |
| `GET` | `/api/v1/admin/notifications/analytics`| Campaign click-through rate and delivery analytics. |
