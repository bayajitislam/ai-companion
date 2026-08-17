# Lashara — Guest Experience, Character Access & Monetization Backend/Admin Plan

## Purpose

This document adds the next product layer to Lashara before Flutter development.

The goal is to make the Backend + Admin support:

1. Anonymous guest users
2. One free featured character for guests
3. Locked characters visible to guests
4. Login/registration conversion
5. User-created characters available after registration
6. Guest-to-registered conversion analytics
7. Configurable free-user message limits
8. Configurable interstitial-ad eligibility
9. Future VIP/subscription support without redesigning the architecture

**Important:** Implement these items one by one. Do not start Flutter until the Backend + Admin contract is stable.

---

# Product Model

## Guest Experience

A newly installed user does NOT need to register immediately.

Guest opens Lashara:

```text
Lashara
   ↓
Home
   ↓
Character Gallery
   ↓
Featured Character = UNLOCKED
Other Characters = LOCKED
Create Character = LOCKED
   ↓
Guest opens Featured Character
   ↓
Character sends default opening message
   ↓
Guest sends first message
   ↓
AI responds
   ↓
Guest attempts another message
   ↓
Registration/Login Gate
```

### Guest limits

Default:

```text
Guest AI replies: 1
```

This must be configurable from Admin.

Do NOT permanently hard-code the number in Flutter.

---

# Character Access Model

## Guest

Guest can:

```text
✓ View character gallery
✓ View character cards
✓ View featured character
✓ Open featured character
✓ Send limited chat
✓ Receive limited AI response
✓ See locked characters
✓ See character details that are intentionally public
✓ See login/register CTA
```

Guest cannot:

```text
✗ Chat with locked characters
✗ Create characters
✗ Save unlimited conversations
✗ Access registered-user features
✗ Access VIP features
```

## Registered Free User

Registered user can:

```text
✓ Access all free characters
✓ Chat with free characters
✓ Create characters if enabled
✓ Save conversations
✓ Continue conversations across sessions
✓ Receive configured free-tier ads
```

## VIP / Premium

Future:

```text
✓ Premium characters
✓ No ads
✓ Premium model
✓ Higher limits
✓ Premium features
```

Do not build the complete VIP system now unless required.

Build the architecture so it can be added later.

---

# Guest Analytics

Guest analytics is a REQUIRED product feature.

The Admin Dashboard should show:

```text
Total Guest Users
Today's Guests
7-Day Guests
30-Day Guests

Guests → Registered
Guest Conversion Rate

Guest First Chat Started
Guest First AI Response
Guest Registration Started
Guest Registration Completed

Guest → Free User
Guest → VIP User (future)
```

The most important metric:

```text
Guest Conversion Rate =
Registered Users originating from Guest
/
Unique Guest Users
× 100
```

Do NOT rely only on page views.

Track meaningful product events.

---

# Guest Identity

Do not create a full PostgreSQL User account for every anonymous install.

Use an anonymous guest identity/session.

Recommended:

```text
guest_session
```

with a server-generated random identifier.

Never use:

```text
email
device IMEI
phone number
advertising ID
```

as the primary guest identity.

The guest ID should be random and non-sensitive.

Example:

```text
guest_id = UUID
```

---

# Guest-to-User Attribution

When a guest registers:

```text
Guest Session
      ↓
Registration
      ↓
User Account
      ↓
guest_id / acquisition attribution linked to User
```

This allows Admin to answer:

> How many users came from the guest experience?

Do not merge the guest session into the user account by blindly copying untrusted client data.

The Backend should perform the association.

---

# Event Analytics

Create a lightweight server-side event system.

Suggested events:

```text
app_open
guest_session_created
character_gallery_viewed
guest_featured_character_opened
guest_chat_started
guest_ai_response_generated
guest_login_gate_shown
registration_started
registration_completed
guest_converted
character_locked_clicked
character_created
free_chat_started
interstitial_eligible
interstitial_completed
```

Do not store full chat messages as analytics events.

Analytics should contain metadata, not sensitive conversation content.

Example:

```json
{
  "event": "guest_chat_started",
  "guest_id": "...",
  "character_id": "...",
  "timestamp": "..."
}
```

---

# Admin Configuration

Create a dedicated Admin section:

```text
Settings
  └── Guest & Monetization
```

Recommended configuration:

```text
GUEST EXPERIENCE
────────────────────────
Guest Experience       ON/OFF
Featured Character     [Character]
Guest AI Replies       [1]

CHARACTER ACCESS
────────────────────────
Guest Can Browse       ON
Guest Can Chat Only Featured Character  ON
Guest Can Create       OFF

FREE USER
────────────────────────
Free Chat              ON
Interstitial Ads       ON/OFF
Messages Before Ad     [10]

FUTURE VIP
────────────────────────
VIP Enabled             OFF
```

All values must be validated server-side.

---

# Admin Character Manager

Every character should have access metadata.

Suggested fields:

```text
id
name
description
avatar
category
system_prompt
status
visibility
access_level
is_featured
is_active
created_at
updated_at
```

Access level:

```text
FREE
PREMIUM
```

Future:

```text
PRIVATE
CREATOR
```

Do NOT create separate hard-coded tables for every future tier.

---

# Featured Character

Admin should be able to select:

```text
Featured Guest Character
```

Only one active featured character should be selected for the guest experience.

Recommended rule:

```text
is_featured = true
```

must be unique among active characters.

If the Admin changes the featured character:

```text
Old Featured Character → normal/free/locked
New Character → Featured
```

No Flutter update should be required.

---

# Character Gallery UX Contract

Flutter should receive character access state from Backend.

Example:

```json
{
  "id": "character_123",
  "name": "Aiko",
  "avatar_url": "...",
  "access": "GUEST_ALLOWED",
  "locked": false
}
```

Locked example:

```json
{
  "id": "character_456",
  "name": "Miyu",
  "avatar_url": "...",
  "access": "LOGIN_REQUIRED",
  "locked": true
}
```

The Flutter UI should not invent access rules.

Backend decides.

---

# API Design

Keep APIs versioned:

```text
/api/v1
```

Recommended endpoints:

## Public/Guest

```text
GET /api/v1/config
GET /api/v1/characters
POST /api/v1/guest/session
POST /api/v1/guest/chat
POST /api/v1/analytics/events
```

Exact route names may be adapted to the existing architecture.

Do not create duplicate APIs if an existing endpoint can safely support the requirement.

---

# Guest Session API

Example:

```text
POST /api/v1/guest/session
```

Response:

```json
{
  "guest_token": "...",
  "featured_character_id": "...",
  "guest_ai_replies_remaining": 1
}
```

The guest token must NOT be a normal user JWT.

Use a separate guest-session mechanism with limited permissions.

---

# Guest Chat Security

Guest chat must have strict backend enforcement.

Required:

```text
Guest Token
    ↓
Validate Guest Session
    ↓
Check Featured Character
    ↓
Check Remaining Guest AI Replies
    ↓
Generate AI
    ↓
Increment Usage
```

A guest must NOT be able to modify:

```text
character_id
user_id
tier
message limits
VIP status
usage counters
```

to bypass restrictions.

---

# Guest Abuse Protection

Anonymous AI access is expensive.

Implement protection before launch:

```text
✓ IP rate limit
✓ Guest session rate limit
✓ Request size limit
✓ AI token limit
✓ Guest AI reply limit
✓ Duplicate request protection
✓ Idempotency
✓ Kill switch
```

Do not depend on IP alone.

Multiple users can share an IP.

---

# Message Counting

Use server-side counters.

For guest:

```text
guest_ai_replies_used
guest_ai_replies_allowed
```

For free user:

```text
free_ai_responses_since_ad
free_ad_threshold
```

Do not rely on Flutter counters.

---

# Interstitial Ad Eligibility

The Backend should decide when an ad becomes eligible.

Example configuration:

```text
free_messages_before_interstitial = 10
```

Flow:

```text
AI Response #1
AI Response #2
...
AI Response #10
       ↓
Backend marks:
ad_eligible = true
       ↓
Flutter may display interstitial
       ↓
User continues
       ↓
Counter reset
```

The backend should not attempt to display the ad.

Flutter owns actual AdMob UI.

Backend owns eligibility and anti-abuse logic.

---

# Important Ad Rule

Do not force an interstitial before the AI response.

Correct:

```text
User sends message
      ↓
AI response
      ↓
Response complete
      ↓
Ad eligible
      ↓
Flutter shows ad
```

This keeps the chat experience natural.

---

# Analytics for Ads

Track:

```text
interstitial_eligible
interstitial_requested
interstitial_loaded
interstitial_shown
interstitial_failed
interstitial_dismissed
```

Do not count an ad as "shown" just because the backend said it was eligible.

Actual ad display must be reported by the client.

---

# Database Changes

Before changing the database, inspect the current schema.

Possible additions:

```text
guest_sessions
guest_events
analytics_events
```

Possible character fields:

```text
access_level
is_featured
is_active
```

Possible user attribution:

```text
signup_guest_session_id
acquisition_source
```

Possible usage tracking:

```text
guest_ai_replies_used
free_ai_responses_since_ad
```

Do not duplicate existing tables/fields.

Use Alembic migration.

Never manually alter production PostgreSQL tables without a migration.

---

# Recommended Analytics Tables

## guest_sessions

Suggested conceptual fields:

```text
id
guest_token_hash
created_at
last_seen_at
first_character_id
converted_user_id
converted_at
expires_at
```

Store a hash of a guest credential/token rather than storing a reusable raw secret where practical.

## analytics_events

Suggested conceptual fields:

```text
id
event_name
guest_session_id nullable
user_id nullable
character_id nullable
metadata JSONB
created_at
```

Keep metadata small.

Never store:
```text
password
JWT
API key
full chat message
full system prompt
```

---

# Admin Analytics Dashboard

Create:

```text
Analytics
```

Dashboard cards:

```text
Guests Today
Guests 7D
Guests 30D

New Registered Users
Guest Conversions
Guest Conversion Rate

Guest Chats Started
Guest AI Replies

Locked Character Clicks
Character Creation Attempts

Ad Eligible Events
Ad Shown Events
```

Charts:

```text
Guest Growth
Guest → Signup Funnel
Character Popularity
Guest Conversion by Day
```

---

# Guest Funnel

Admin should visualize:

```text
INSTALL / APP OPEN
        ↓
GUEST SESSION
        ↓
CHARACTER GALLERY
        ↓
FEATURED CHARACTER
        ↓
FIRST AI RESPONSE
        ↓
LOGIN GATE
        ↓
REGISTRATION
        ↓
REGISTERED USER
```

Example:

```text
10,000 Guests
    ↓
7,000 Featured Character Opened
    ↓
5,000 First AI Responses
    ↓
2,000 Registration Started
    ↓
1,200 Registered
```

Conversion:

```text
1,200 / 10,000 = 12%
```

This is more valuable than simply counting installs.

---

# Character Lock Strategy

Guest should SEE other characters.

Do not hide them.

Example:

```text
┌─────────────────────────────┐
│ Aiko                        │
│ ✓ Try Me                    │
└─────────────────────────────┘

┌─────────────────────────────┐
│ Reina                       │
│ 🔒 Sign up to chat          │
└─────────────────────────────┘

┌─────────────────────────────┐
│ Yuna                        │
│ 🔒 Sign up to chat          │
└─────────────────────────────┘
```

This creates curiosity and gives users a reason to register.

For future premium characters:

```text
🔒 VIP
```

Do not use misleading claims such as "free" when access requires payment.

---

# Character Creation

Guest:

```text
Create Character
      ↓
Login Required
```

Registered free user:

```text
Create Character
      ↓
Allowed if Admin setting is enabled
```

Future:

```text
Creator limits
Premium character creation
Character publishing
Character marketplace
```

Do not build the marketplace now.

Only make the data model extensible.

---

# Step-by-Step Implementation Order

## STEP 1 — Audit Existing Architecture

AI assistant must inspect:

```text
backend/
admin/
database models
auth
characters
conversations
messages
config
AI gateway
analytics if present
```

Do not modify code yet.

Output:

```text
Existing:
Missing:
Reusable:
Conflict:
Recommended files:
```

---

## STEP 2 — Design Guest Session

Implement:

```text
guest_sessions
```

and:

```text
POST /api/v1/guest/session
```

Tests:

```text
[ ] Guest session created
[ ] Random guest identity
[ ] Guest token cannot access user APIs
[ ] Guest token expiration
[ ] Invalid guest token rejected
```

---

## STEP 3 — Character Access Rules

Implement:

```text
FREE
PREMIUM
GUEST_ALLOWED
LOGIN_REQUIRED
```

Do not duplicate authorization logic in multiple services.

Create one backend access policy.

Tests:

```text
[ ] Guest → featured character = allowed
[ ] Guest → other free character = denied
[ ] Guest → premium character = denied
[ ] Registered → free character = allowed
[ ] Registered → premium character = denied
```

---

## STEP 4 — Featured Character Admin

Admin:

```text
Characters → Set as Guest Featured
```

Tests:

```text
[ ] Only one active featured character
[ ] Changing featured character works
[ ] Disabled character cannot become featured
[ ] Guest API returns correct character
```

---

## STEP 5 — Guest Chat

Implement one AI response.

Tests:

```text
[ ] First guest AI response works
[ ] Second guest AI response denied
[ ] Wrong character denied
[ ] Guest cannot change tier
[ ] Guest cannot change model
[ ] Guest cannot bypass counter
```

---

## STEP 6 — Registration Conversion

When guest registers:

```text
guest_session
      ↓
user
```

Store attribution.

Tests:

```text
[ ] Guest registration attributed
[ ] Guest conversion counted
[ ] Duplicate conversion prevented
[ ] Normal registration still works
```

---

## STEP 7 — Analytics Events

Implement events.

Start with only high-value events.

Required:

```text
guest_session_created
guest_chat_started
guest_ai_response_generated
guest_login_gate_shown
registration_started
registration_completed
guest_converted
locked_character_clicked
```

Do not build a massive analytics engine.

---

## STEP 8 — Admin Analytics

Build:

```text
/analytics
```

Minimum:

```text
Guests Today
Guests 7D
Guests 30D
Conversions
Conversion Rate
Guest Chats
```

Then funnel visualization.

---

## STEP 9 — Free User Message Counter

Implement:

```text
free_ai_responses_since_ad
```

Admin setting:

```text
free_messages_before_interstitial
```

Default:

```text
10
```

Tests:

```text
[ ] Counter increments
[ ] Threshold configurable
[ ] Eligibility generated correctly
[ ] Counter resets correctly
[ ] VIP excluded
```

---

## STEP 10 — Ad Eligibility API

Expose only what Flutter needs.

Example:

```json
{
  "ad_eligible": true
}
```

Never send AdMob private credentials.

Flutter will handle actual ad presentation.

---

## STEP 11 — Admin Monetization Settings

Add:

```text
Guest Experience
Free User Monetization
Ad Configuration
```

Every setting must have:

```text
validation
audit log
safe defaults
```

---

## STEP 12 — Security Tests

Run abuse scenarios:

```text
Guest token replay
Guest counter manipulation
Guest character manipulation
Guest → premium character
Guest → user endpoint
Free user → VIP endpoint
Forged tier
Forged ad counter
Forged guest ID
```

Everything must be enforced by FastAPI.

---

## STEP 13 — Final Backend Test

Run:

```bash
cd backend
.venv\Scripts\python.exe -m pytest
```

Expected:

```text
0 failed
```

---

## STEP 14 — Final Admin Build

Run:

```bash
cd admin
npm.cmd run build
```

Expected:

```text
0 compilation errors
0 TypeScript errors
```

---

# Product Defaults for V1

Recommended starting configuration:

```text
Guest Experience: ON

Guest Featured Character: Admin selected

Guest AI Replies: 1

Guest Can Browse Characters: YES

Guest Can Chat With Other Characters: NO

Guest Can Create Character: NO

Free User Chat: YES

Interstitial Ads: OFF initially if Play Store approval is being tested

Messages Before Interstitial: 10

VIP: OFF / FUTURE
```

When monetization is activated:

```text
Interstitial Ads: ON
Messages Before Interstitial: 10
```

The value remains Admin-configurable.

---

# Important Product Principle

Do not optimize only for ad revenue.

Optimize:

```text
Guest Experience
       ↓
First AI Wow Moment
       ↓
Registration
       ↓
Retention
       ↓
Monetization
```

The first AI interaction is the product's sales pitch.

Do not put an ad before the first meaningful AI response.

---

# Definition of Done

Backend/Admin is ready for Flutter only when:

```text
[ ] Guest session works
[ ] Guest first chat works
[ ] Second guest message is blocked
[ ] Featured character configurable
[ ] Other characters visible but locked
[ ] Character access server-authoritative
[ ] Guest-to-user attribution works
[ ] Guest analytics works
[ ] Conversion analytics works
[ ] Free message counter works
[ ] Ad eligibility works
[ ] Admin settings work
[ ] Security tests pass
[ ] Existing tests pass
[ ] Admin build passes
[ ] API contract documented
```

Final status:

```text
LASHARA GUEST + CHARACTER + MONETIZATION BACKEND/ADMIN GATE

STATUS: NOT READY

Do not begin Flutter until all required items are PASS.
```

# Future V2/V3 Direction

This architecture should later support:

```text
V2
├── AdMob production monetization
├── RevenueCat subscriptions
├── VIP tier
├── Premium characters
├── Better analytics
└── Advanced memory

V3
├── Voice chat
├── Image generation
├── Character creator
├── Character sharing
├── Creator accounts
└── Character marketplace

Future
├── Web app
├── Additional AI providers
├── More monetization
└── International expansion
```

Do not implement these future features now.

Only ensure today's architecture does not make them unnecessarily difficult later.

# END
