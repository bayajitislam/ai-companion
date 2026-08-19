# ADR-003: Guest Session Token & Trial Limit Model

- **Status**: ACCEPTED
- **Context**: Onboarding drop-off occurs when users are forced to register before testing the product.
- **Decision**: Introduce guest session tokens (`X-Guest-Token`) allowing unauthenticated trial chat with featured waifu characters, subject to backend limits (`AppConfig.guest_ai_replies_limit`). Attribute conversions to `signup_guest_session_id` upon registration.
- **Consequences**: Maximizes onboarding conversion while protecting backend AI quota.
