# Lashara — Database Schema & Migrations Reference

---

## 1. Alembic Migrations Directory (`backend/alembic/versions/`)

| Revision ID | Description / Table Introduced | Key Schema Additions |
|---|---|---|
| `001` | `create_users_table` | `users` table (`id`, `email`, `hashed_password`, `is_active`, `is_superuser`, `created_at`) |
| `002` | `add_google_id_and_otp_fields` | Added `google_id`, `otp_code`, `otp_expires_at` to `users` |
| `003` | `create_characters_table` | `characters` table (`id`, `name`, `title`, `system_prompt`, `greeting`, `category`, `is_public`) |
| `004` | `create_conversations_and_messages` | `conversations` & `messages` tables |
| `005` | `create_configs_and_reports` | `app_configs` & `reports` tables |
| `006` | `add_summary_to_conversations` | Added `summary` column for conversation memory context |
| `007` | `add_is_premium_and_category` | Added `is_premium` to `users`, `category` to `characters` |
| `008` | `multi_provider_ai_config` | Added `active_provider`, `gemini_model`, `openai_model`, `ai_kill_switch_enabled` to `app_configs` |
| `009` | `add_cloudinary_cdn_config` | Added Cloudinary CDN configuration columns |
| `010` | `add_smtp_and_google_config` | Added SMTP & Google OAuth client ID columns |
| `011` | `add_kill_switch_and_idempotency` | Added `idempotency_key` to `messages` |
| `012` | `add_audit_logs_table` | `audit_logs` table (`id`, `user_id`, `action`, `resource`, `ip_address`, `details_json`, `created_at`) |
| `013` | `add_banned_ips_table` | `banned_ips` table (`id`, `ip_address`, `reason`, `banned_by_id`, `created_at`) |
| `014` | `add_version_control` | Added `min_android_version`, `min_ios_version`, `force_update_message` to `app_configs` |
| `015` | `add_system_error_logs_table` | `system_error_logs` table (`id`, `error_type`, `message`, `stack_trace`, `created_at`) |
| `016` | `add_guest_and_monetization_tables` | `guest_sessions` table, `analytics_events` table, `access_level`, `is_featured`, `signup_guest_session_id`, `guest_ai_replies_limit`, `interstitial_ad_frequency` |

---

## 2. Core Entities

### Users (`users`)
- `id` (UUID, PK)
- `email` (String, Unique)
- `hashed_password` (String)
- `full_name` (String, Nullable)
- `is_active` (Boolean)
- `is_superuser` (Boolean)
- `is_premium` (Boolean, Server default: `false`)
- `signup_guest_session_id` (UUID, FK -> `guest_sessions.id`)
- `google_id` (String, Nullable)
- `total_tokens_used` (Integer, Default: 0)

### Guest Sessions (`guest_sessions`)
- `id` (UUID, PK)
- `guest_token_hash` (String, Unique, Index)
- `ai_replies_used` (Integer, Default: 0)
- `first_character_id` (UUID, FK -> `characters.id`)
- `converted_user_id` (UUID, FK -> `users.id`, Nullable)
- `converted_at` (DateTime, Nullable)
- `expires_at` (DateTime)

### Characters (`characters`)
- `id` (UUID, PK)
- `name` (String)
- `title` (String)
- `system_prompt` (Text)
- `greeting` (Text)
- `category` (String)
- `access_level` (String: `FREE`, `LOGIN_REQUIRED`, `VIP_REQUIRED`)
- `is_featured` (Boolean, Default: `false`)
- `is_public` (Boolean, Default: `true`)
- `is_active` (Boolean, Default: `true`)
