# Feature Specification — Guest Experience & Registration Funnel

---

## 1. Overview & Business Intent
The Guest Experience enables zero-friction user onboarding. Users can try out the AI companion platform immediately with 1 click without creating an account.

---

## 2. Key Architecture Components

1. **Guest Session Token**:
   - Generated client-side or on `POST /api/v1/guest/session`.
   - Stored in Flutter `FlutterSecureStorage` as `guest_session_token`.
   - Forwarded on HTTP requests via header `X-Guest-Token`.

2. **Trial Message Limit**:
   - Configured dynamically via `AppConfig.guest_ai_replies_limit` (Default: `1` free reply).
   - Tracked in `guest_sessions.ai_replies_used`.
   - When limit is reached, backend returns `403 Forbidden` with detail `"Guest free reply limit reached"`.

3. **Registration Conversion Attribution**:
   - When the user registers or logs in via Google 1-Tap, the client passes `signup_guest_session_id`.
   - The backend records `converted_user_id` and `converted_at` in `guest_sessions` table and links `users.signup_guest_session_id`.
   - Emits `analytics_events` entry with event `guest_converted_to_user`.

4. **Flutter UI Integration**:
   - `GuestChatScreen` displays trial conversation with featured waifu.
   - When limit is reached, a bottom-sheet modal (`_showRegistrationGateModal`) prompts the user to create a free account.
