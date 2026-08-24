# Lashara — Database Schema & Data Models Specification

> **Database Engine:** PostgreSQL 17 / SQLite (Dev & Unit Testing)  
> **ORM Layer:** SQLAlchemy 2.x (Async Engine & AsyncSession)  
> **Migration Manager:** Alembic  
> **Current Database Revision:** `027` (Verified Up-to-Date)

---

## 1. Migration History & Revision Head

The database schema is managed strictly via Alembic revisions. Production tables must never be altered manually.

- **Initial Baseline**: Revision `001` (Core users, characters, conversations, messages).
- **Guest & Monetization**: Revision `016` (Guest sessions, analytics, audit logs, banned IPs).
- **Payment Hardening & Telemetry**: Revisions `017`–`026` (Payment transactions, FCM campaigns, system error telemetry).
- **Latest Revision (`027`)**: Enhanced user deletion scheduling (`deletion_requested_at`), OTP hashing, and notification click tracking.

Verification Command:
```bash
python scripts/verify_migrations.py
# Output: Current DB Revision: 027 | Alembic Head Revision: 027 (UP-TO-DATE)
```

---

## 2. Core Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : has
    USERS ||--o{ CHARACTERS : creates
    USERS ||--o{ PAYMENT_TRANSACTIONS : owns
    USERS ||--o{ AUDIT_LOGS : performs
    USERS ||--o{ USER_FAVORITES : favorites
    
    GUEST_SESSIONS ||--o{ CONVERSATIONS : initiates
    GUEST_SESSIONS ||--o{ ANALYTICS_EVENTS : generates
    
    CHARACTERS ||--o{ CONVERSATIONS : participates_in
    CHARACTERS ||--o{ USER_FAVORITES : favorited_by
    
    CONVERSATIONS ||--o{ MESSAGES : contains
    
    USERS {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        string avatar_url
        boolean is_active
        boolean is_superuser
        boolean is_verified
        boolean is_premium
        timestamp premium_until
        string fcm_token
        boolean push_notifications_enabled
        int daily_message_count
        date last_message_date
        int bonus_energy
        date bonus_energy_date
        timestamp deletion_requested_at
        timestamp created_at
        timestamp updated_at
    }

    GUEST_SESSIONS {
        uuid id PK
        string guest_token_hash UK
        string device_uuid
        int message_count
        uuid converted_user_id FK
        timestamp last_active_at
        timestamp created_at
    }

    CHARACTERS {
        uuid id PK
        string name
        string tagline
        string avatar_url
        text description
        text system_prompt
        text first_message
        boolean is_featured
        boolean is_public
        boolean is_approved
        string category
        string tags
        uuid creator_id FK
        timestamp created_at
    }

    CONVERSATIONS {
        uuid id PK
        uuid user_id FK
        uuid guest_session_id FK
        uuid character_id FK
        text summary
        timestamp created_at
        timestamp updated_at
    }

    MESSAGES {
        uuid id PK
        uuid conversation_id FK
        string sender_type
        text content
        int tokens_used
        timestamp created_at
    }

    PAYMENT_TRANSACTIONS {
        uuid id PK
        uuid user_id FK
        string provider
        string product_id
        string transaction_id UK
        string original_transaction_id
        string event_type
        string status
        timestamp expires_at
        text raw_payload_json
        timestamp created_at
    }
```

---

## 3. Detailed Model Descriptions

### `User` (`users`)
Represents registered users, administrators, and upgraded VIP subscribers.
- `id` (UUID, Primary Key)
- `email` (String, Unique, Indexed)
- `hashed_password` (String, Argon2id encrypted hash)
- `is_premium` (Boolean, Defaults to `False`. Authoritative VIP flag)
- `premium_until` (Timestamp UTC, expiration timestamp managed by RevenueCat webhook)
- `fcm_token` (String, Unique device push notification identifier)
- `deletion_requested_at` (Timestamp UTC, nullable; schedules permanent purge 30 days after deletion request)

### `GuestSession` (`guest_sessions`)
Maintains isolated anonymous trial sessions without requiring user credentials.
- `id` (UUID, Primary Key)
- `guest_token_hash` (String, Unique SHA-256 hash of guest session secret)
- `device_uuid` (String, Hardware-backed client UUID)
- `message_count` (Integer, tracks trial consumption against configured guest limit)
- `converted_user_id` (UUID Nullable FK, populated upon user registration)

### `PaymentTransaction` (`payment_transactions`)
Server-side immutable ledger of all In-App Purchases and RevenueCat webhook events.
- `transaction_id` (String, Indexed; prevents duplicate replay attacks)
- `event_type` (`INITIAL_PURCHASE`, `RENEWAL`, `CANCELLATION`, `EXPIRATION`, `REFUND`, `BILLING_ISSUE`)
- `status` (`ACTIVE`, `EXPIRED`, `CANCELED`, `REFUNDED`)
- `raw_payload_json` (Text, stores full cryptographically verified webhook payload for audit)

### `AuditLog` (`audit_logs`)
Captures administrative mutations performed in the Admin Operator Vault.
- `admin_user_id` (UUID FK, Admin performing the action)
- `action` (`CONFIG_UPDATE`, `USER_PROMOTE`, `IP_BAN`, `CHARACTER_APPROVE`, etc.)
- `resource_type` / `resource_id` (Target entity)
- `details_json` (JSON representation of modified state)

### `SystemErrorLog` (`system_error_logs`)
Centralized telemetry capturing 5xx runtime exceptions and unhandled application failures.
- `endpoint`, `method`, `status_code`
- `error_message`, `stack_trace`
- `ip_address`, `user_id`
