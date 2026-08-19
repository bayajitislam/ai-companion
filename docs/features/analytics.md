# Feature Specification — Telemetry, Funnel Analytics & Reports

---

## 1. Analytics Events & Guest Conversion Tracking

- Table: `analytics_events`
- Event Types:
  - `guest_session_created`
  - `guest_chat_started`
  - `guest_limit_reached`
  - `guest_converted_to_user`
  - `user_message_sent`

---

## 2. Admin Reporting & Data Export

- Telemetry dashboard displays total tokens used, model cost estimations, and guest conversion percentages.
- Admin Exporters:
  - AI Model Usage CSV Exporter (`admin/src/app/page.tsx`)
  - User Accounts Vault CSV Exporter (`admin/src/app/users/page.tsx`)
