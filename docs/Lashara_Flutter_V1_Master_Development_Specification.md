# Lashara — Flutter V1 Master Development Specification

**Product:** Lashara — Anime AI Characters  
**Tagline:** Meet someone worth talking to.  
**Platform:** Flutter Mobile  
**Architecture:** MVVM + Repository Pattern  
**State Management + Dependency Injection:** Riverpod  
**Networking:** Dio + WebSocket  
**Backend:** FastAPI `/api/v1`  
**Admin:** Next.js Admin Vault  
**Current Phase:** Flutter V1  
**Status:** Master implementation contract

---

## 1. Purpose

This is the single source of truth for Flutter V1.

The Backend and Admin are already implemented. Flutter is a client and must consume the existing backend contract rather than recreate backend business logic.

V1 goals:

- Production-oriented architecture
- Easy for an AI coding assistant to understand
- Maintainable and testable
- Guest-first onboarding
- Fast AI chat experience
- Ready for future V2 without overbuilding V1

---

## 2. Architecture Constitution

**FastAPI is the source of truth.**

Flutter must NOT independently decide:

- User permissions
- Character access
- Guest limits
- VIP status
- AI model selection
- Ad eligibility
- Message limits
- Security policies

Flutter displays and reacts to backend decisions.

Architecture:

```text
UI / View
   ↓
ViewModel / Notifier
   ↓
Repository
   ↓
Data Source / API Service
   ↓
Dio / WebSocket
   ↓
FastAPI
```

---

## 3. Technology Rules

### Required

- Flutter / Dart
- Riverpod
- MVVM
- Repository Pattern
- Dio
- WebSocket
- GoRouter
- Secure token storage

### Do NOT use

- GetX
- Provider
- Bloc/Cubit
- MobX
- Multiple competing state-management systems

Riverpod handles both state management and dependency injection.

---

## 4. Riverpod + Dependency Injection

Riverpod replaces GetX dependency injection.

Conceptual dependency tree:

```text
Dio
 ↓
ApiClient
 ↓
Repositories
 ↓
ViewModels / Notifiers
 ↓
Screens
```

Use appropriate:

- `Provider`
- `FutureProvider`
- `StreamProvider`
- `Notifier`
- `AsyncNotifier`

Do not create unnecessarily complex provider graphs.

Never create `Dio()` directly inside widgets or ViewModels.

Dependencies must be provided through Riverpod.

---

## 5. Recommended Folder Structure

```text
lib/
├── app/
│   ├── app.dart
│   ├── router/
│   ├── theme/
│   └── config/
│
├── core/
│   ├── network/
│   │   ├── dio_client.dart
│   │   ├── api_exception.dart
│   │   └── interceptors/
│   ├── storage/
│   ├── websocket/
│   ├── constants/
│   ├── utils/
│   ├── extensions/
│   └── widgets/
│
├── features/
│   ├── splash/
│   ├── guest/
│   ├── auth/
│   ├── home/
│   ├── characters/
│   ├── chat/
│   ├── character_creator/
│   ├── profile/
│   ├── settings/
│   └── analytics/
│
└── main.dart
```

Feature structure:

```text
feature/
├── data/
│   ├── models/
│   ├── datasources/
│   └── repositories/
├── domain/
│   └── entities/
└── presentation/
    ├── screens/
    ├── widgets/
    └── viewmodels/
```

Do not force unnecessary abstractions for trivial features.

---

## 6. API / Networking

Use one centralized Dio client.

Responsibilities:

- Base URL
- Headers
- Auth handling
- Timeouts
- Error normalization
- Development logging
- Request cancellation where useful

Do not put business logic in Dio interceptors.

All backend APIs use:

```text
/api/v1
```

Never guess an endpoint or response schema. Inspect the existing FastAPI contract first.

---

## 7. Authentication

Supported:

```text
Email Registration
Email Login
Google Sign-In
```

Flutter handles:

- Auth UI
- Google Sign-In flow
- Token storage
- Refresh
- Logout
- Account deletion
- Auth state

FastAPI remains authoritative.

Never log:

- Passwords
- Access tokens
- Refresh tokens
- API keys

Use secure platform storage for auth credentials.

---

## 8. Guest Session

A new user can use Lashara without registering.

Flow:

```text
App Launch
 ↓
Create/restore guest session
 ↓
Get public configuration
 ↓
Get characters
 ↓
Show Featured Character
```

Guest session is NOT a normal user account.

Do not invent a local user account for guests.

Backend performs guest-to-user attribution during registration.

---

## 9. Guest Experience

Guest can:

```text
✓ Browse character gallery
✓ See all appropriate character cards
✓ See Featured Character
✓ Open Featured Character
✓ Send the allowed limited chat
✓ Receive the allowed AI response
✓ See locked characters
✓ See registration CTA
```

Guest cannot:

```text
✗ Chat with locked characters
✗ Create characters
✗ Access VIP features
✗ Bypass guest limits
```

The current backend default is one guest AI reply unless Admin changes the configuration.

---

## 10. Character Access

Backend access states include:

```text
GUEST_ALLOWED
LOGIN_REQUIRED
ALLOWED
VIP_REQUIRED
```

Flutter renders these states.

Unknown permission states must fail closed:

```text
Unknown access
 ↓
Do not allow chat
```

Never hard-code the Featured Character ID.

The backend selects the active Featured Character.

---

## 11. Character Gallery

Guests should SEE other characters even when locked.

Example:

```text
Aiko
[CHAT]

Reina
[LOCKED — Create account to chat]

Yuna
[LOCKED — Create account to chat]
```

For future VIP characters:

```text
[VIP]
```

Do not make the gallery look broken.

Character art is the main visual focus.

---

## 12. Guest Chat

Flow:

```text
Featured Character
 ↓
Opening message
 ↓
Guest sends message
 ↓
Backend validates guest session
 ↓
Backend validates character access
 ↓
Backend validates guest limit
 ↓
AI response streams
 ↓
Guest usage increments
 ↓
Next attempt → Registration Gate
```

Do not implement the guest limit in Flutter as the security mechanism.

Backend enforcement is mandatory.

---

## 13. Chat Streaming

Use WebSocket according to the current backend implementation.

Conceptual route:

```text
/api/v1/ws/conversations/{conversation_id}
```

Flow:

```text
Connect
 ↓
Authenticate
 ↓
Send message
 ↓
Receive chunks
 ↓
Render incrementally
 ↓
Receive completion
 ↓
Finalize message
```

Handle:

- Connection failure
- Timeout
- Reconnection
- Authentication expiry
- AI kill switch
- Stream interruption
- Duplicate send
- Server errors

---

## 14. Idempotency

For each intentional AI message submission, create a unique idempotency key.

For a network retry of the same intentional request, reuse the same key.

Do not reuse keys for different messages.

This prevents duplicate AI generation.

---

## 15. Chat States

Chat UI must support:

```text
Initial
Loading
Connected
Sending
Streaming
Completed
Error
Offline
Reconnecting
Limit Reached
Login Required
AI Unavailable
```

Never leave the user with an infinite spinner.

Failed messages should offer a retry where appropriate.

---

## 16. AI Kill Switch

Backend may disable AI generation.

Flutter should show a friendly message:

```text
AI chat is temporarily unavailable.
Please try again later.
```

Never expose provider/API/database errors to users.

---

## 17. Registered Free User

After registration:

```text
Free User
 ↓
Browse characters
 ↓
Access allowed free characters
 ↓
Chat
 ↓
Backend counts AI responses
 ↓
Ad eligibility reached
 ↓
Flutter may show interstitial
```

Do not locally calculate VIP or free-tier authorization.

---

## 18. AdMob

Actual ad display belongs to Flutter.

Backend determines:

```text
ad_eligible
```

Flutter handles:

```text
Load ad
Show ad
Dismiss ad
Ad load failure
```

Never trust local VIP state.

Recommended UX:

```text
AI response finishes
 ↓
Backend says ad eligible
 ↓
Flutter checks loaded interstitial
 ↓
Show
 ↓
Dismiss
 ↓
Continue chat
```

Do not interrupt the first meaningful AI response.

Do not show an ad before an AI response finishes.

---

## 19. Ad Analytics

Track client events where appropriate:

```text
interstitial_eligible
interstitial_shown
interstitial_failed
interstitial_dismissed
```

Never send:

- Tokens
- Passwords
- API keys
- Full chat messages
- System prompts

---

## 20. VIP Preparation

V1 does not implement full RevenueCat subscriptions.

Architecture must support:

```text
FREE
VIP
```

Future VIP may include:

- No ads
- Premium characters
- Better model
- Higher limits
- Additional features

Do not build RevenueCat unless explicitly requested.

---

## 21. Analytics

High-value events include:

```text
app_open
guest_session_created
character_gallery_viewed
guest_featured_character_opened
guest_chat_started
guest_ai_response_generated
guest_login_gate_shown
locked_character_clicked
registration_started
registration_completed
guest_converted
character_created
interstitial_eligible
interstitial_shown
```

Analytics should contain minimal metadata.

Never send sensitive data.

---

## 22. Character Creator

Guest:

```text
Create Character
 ↓
Login Required
```

Registered user can use the creator if the backend allows it.

V1 does NOT build:

- Character marketplace
- Creator economy
- Public character sharing
- Character payments
- Social character discovery

---

## 23. Navigation

Use GoRouter.

Suggested routes:

```text
/
/home
/characters
/characters/:id
/chat/:conversationId
/create-character
/login
/register
/profile
/settings
```

Route guards handle navigation UX, but backend remains authoritative for permissions.

---

## 24. Error Handling

Create a centralized error system.

Suggested categories:

```text
NetworkError
AuthenticationError
AuthorizationError
ValidationError
GuestLimitError
CharacterLockedError
AIUnavailableError
RateLimitError
ServerError
UnknownError
```

Handle at the repository/API boundary rather than duplicating parsing in widgets.

At minimum support:

```text
400
401
403
404
409
422
429
500
502
503
```

Never display raw stack traces.

---

## 25. Offline / Network Handling

Handle:

```text
No internet
Timeout
Connection lost
WebSocket disconnected
Server unavailable
```

For failed chat sends:

```text
Message failed
[Retry]
```

Retry must preserve idempotency for the same intentional request.

---

## 26. Theme

Use the finalized Lashara design system.

Support:

```text
Dark
Light
```

Centralize:

```text
AppColors
AppTypography
AppSpacing
AppRadius
AppShadows
```

Do not hard-code colors throughout widgets.

---

## 27. UI/UX Principles

Lashara should feel:

```text
Premium
Anime-inspired
Romantic
Modern
Clean
Fast
Immersive
```

Avoid:

```text
Excessive neon
Overloaded screens
Tiny text
Aggressive ads
Confusing navigation
Cheap-looking UI
```

Character artwork should be the primary visual focus.

---

## 28. Repository Rules

Repositories hide API/data-source details from ViewModels.

Expected repositories:

```text
AuthRepository
GuestRepository
CharacterRepository
ChatRepository
ConfigRepository
AnalyticsRepository
ProfileRepository
```

A ViewModel should not directly call Dio.

---

## 29. ViewModel Rules

ViewModels are responsible for:

- UI state
- Calling repositories
- Coordinating user actions
- Mapping data into presentation state

ViewModels must NOT:

- Build widgets
- Directly access Dio
- Store secrets
- Implement backend authorization
- Duplicate backend rules

---

## 30. Widget Rules

Widgets should:

- Render state
- Receive input
- Call ViewModel actions
- Display loading/error/success

Widgets must NOT:

- Call Dio
- Create repositories manually
- Calculate VIP status
- Calculate backend permissions
- Decide ad eligibility

---

## 31. Local Storage

Safe local data may include:

```text
Theme preference
UI preferences
Cached public config
Cached character metadata
```

Sensitive authentication data must use secure storage.

Do not store passwords.

---

## 32. Caching

Reasonable cache targets:

```text
Public configuration
Character metadata
Avatar URLs
```

Do not permanently cache authorization decisions.

Refresh backend-controlled access state.

---

## 33. Security Rules

Never:

```text
Hard-code API keys
Hard-code JWT secrets
Trust client VIP state
Trust client ad counters
Trust client guest limits
Expose server stack traces
Log authentication tokens
Store passwords
```

Always:

```text
Use HTTPS in production
Use secure storage
Validate server responses
Fail closed on unknown permissions
Use idempotency
```

---

## 34. AI Coding Assistant Rules

These are mandatory.

1. Read existing code before modifying it.
2. Never create duplicate services/providers/models unnecessarily.
3. Use Riverpod; never introduce GetX.
4. Follow MVVM.
5. Never put API calls inside widgets.
6. FastAPI is the source of truth.
7. Never guess backend schemas.
8. Inspect the backend contract before implementation.
9. Do not add V2 features unless explicitly requested.
10. Do not refactor unrelated code.
11. Keep changes small and testable.
12. Run relevant tests after changes.
13. Do not claim completion without verification.
14. Do not silently change dependencies.
15. Do not introduce unnecessary abstractions.
16. Never bypass backend access policies.
17. Do not hard-code backend-configurable values.
18. If backend changes are required, report them instead of creating a client-side workaround.
19. Preserve existing architecture unless there is an explicit approved reason to change it.
20. Before implementing a new feature, identify which existing Backend/Admin endpoint and data model it uses.

---

## 35. Development Order

### Phase 1 — Foundation

```text
[ ] Flutter project setup
[ ] Environment configuration
[ ] Riverpod setup
[ ] Dependency injection
[ ] Dio client
[ ] Secure storage
[ ] Error system
[ ] GoRouter
[ ] Theme system
```

### Phase 2 — Guest

```text
[ ] App startup
[ ] Public config
[ ] Guest session
[ ] Home
[ ] Character gallery
[ ] Featured character
[ ] Locked character state
```

### Phase 3 — Guest Chat

```text
[ ] Chat screen
[ ] WebSocket
[ ] Streaming
[ ] Guest limit handling
[ ] Registration gate
```

### Phase 4 — Authentication

```text
[ ] Registration
[ ] Login
[ ] Google Sign-In
[ ] Token refresh
[ ] Logout
[ ] Account deletion
```

### Phase 5 — Registered User

```text
[ ] Authenticated home
[ ] Character access
[ ] Chat history
[ ] Character creator
[ ] Profile
[ ] Settings
```

### Phase 6 — Monetization

```text
[ ] AdMob
[ ] Backend ad eligibility
[ ] Interstitial loading
[ ] Interstitial display
[ ] Failure handling
```

### Phase 7 — Analytics

```text
[ ] Client analytics events
[ ] Guest conversion events
[ ] Ad events
```

### Phase 8 — QA

```text
[ ] Unit tests
[ ] Widget tests
[ ] Integration tests
[ ] Real device tests
[ ] Release build
```

---

## 36. Do NOT Build in V1

```text
✗ RevenueCat subscriptions
✗ Web app
✗ Voice chat
✗ Image generation
✗ Character marketplace
✗ Creator marketplace
✗ Public character sharing
✗ Social features
✗ Complex offline AI
✗ Multiple AI provider logic in Flutter
```

Backend may remain future-ready, but Flutter V1 stays focused.

---

## 37. V1 Product Funnel

```text
INSTALL
  ↓
APP OPEN
  ↓
GUEST SESSION
  ↓
HOME
  ↓
CHARACTER GALLERY
  ↓
FEATURED CHARACTER
  ↓
OPENING MESSAGE
  ↓
USER SENDS MESSAGE
  ↓
AI RESPONSE
  ↓
SECOND MESSAGE
  ↓
LOGIN / REGISTER GATE
  ↓
REGISTER
  ↓
FULL CHARACTER EXPERIENCE
  ↓
FREE CHAT
  ↓
AD ELIGIBILITY
  ↓
INTERSTITIAL
  ↓
CONTINUE
```

---

## 38. Definition of Done

Flutter V1 is complete only when:

```text
[ ] MVVM architecture followed
[ ] Riverpod used for state + DI
[ ] No GetX
[ ] Dio centralized
[ ] Secure authentication storage
[ ] Guest session works
[ ] Guest sees character gallery
[ ] Featured character works
[ ] Other characters are locked
[ ] Guest limited chat works
[ ] Registration gate works
[ ] Google login works
[ ] Email auth works
[ ] Token refresh works
[ ] Authenticated chat works
[ ] WebSocket streaming works
[ ] Character creator works if enabled
[ ] Backend access states respected
[ ] Ad eligibility respected
[ ] AdMob works when enabled
[ ] Account deletion works
[ ] Error states handled
[ ] Network failure handled
[ ] Analytics events work
[ ] No sensitive data logged
[ ] Unit tests pass
[ ] Widget tests pass
[ ] Integration tests pass
[ ] Android release build succeeds
[ ] Real-device testing succeeds
```

---

## 39. Final Rule

The V1 objective is:

```text
Guest
  ↓
First AI Wow Moment
  ↓
Registration
  ↓
Retention
```

Do not confuse more features with a better product.

Build a small, polished, fast, reliable first release.

---

## 40. Future V2

After V1 is finished and verified, create a separate V2 document.

Possible V2:

```text
├── RevenueCat VIP
├── Premium characters
├── Better model routing
├── Advanced memory
├── Voice
├── Image generation
├── Character creator improvements
├── Character sharing
└── Advanced analytics
```

Do not turn this V1 document into the V2 specification.

Create a new V2 document when V1 is complete.

---

# END OF LASHARA FLUTTER V1 MASTER SPECIFICATION
