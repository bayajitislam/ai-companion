# Complete Developer Backend Integration Guide

This master guide provides complete instructions and code snippets for frontend developers (Flutter mobile, React/Next.js web, iOS, Android) integrating with the **AI Companion FastAPI Backend**.

---

## 1. Overview & API Base Specifications

- **Base API URL**: `http://localhost:8000/api/v1` (or your production server URL)
- **Interactive OpenAPI (Swagger) Docs**: `http://localhost:8000/docs`
- **ReDoc API Reference**: `http://localhost:8000/redoc`
- **Content Type**: `application/json` for standard REST requests
- **Authorization Header**: `Authorization: Bearer <access_token>`

---

## 2. Authentication & Account Management

### A. Email / Password Registration & Login
#### 1. Register User
`POST /api/v1/auth/register`
```json
{
  "email": "user@example.com",
  "password": "SecretPassword123",
  "full_name": "Jane Doe"
}
```
*Note: Temporary/disposable email domains (tempmail, 10minutemail, etc.) are automatically blocked by the server.*

#### 2. Login User
`POST /api/v1/auth/login`
```json
{
  "email": "user@example.com",
  "password": "SecretPassword123"
}
```
**Response**:
```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "eyJhbGciOi...",
  "token_type": "bearer"
}
```
*Save `access_token` and `refresh_token` in secure client storage (`flutter_secure_storage` on mobile).*

---

### B. Automatic Access Token Refresh
When any API call returns `401 Unauthorized`, exchange your long-lived `refresh_token` for fresh tokens:

`POST /api/v1/auth/refresh`
```json
{
  "refresh_token": "eyJhbGciOi..."
}
```
**Response**:
```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "eyJhbGciOi...",
  "token_type": "bearer"
}
```

---

### C. Google Sign-In Integration

1. Retrieve the **Google ID Token** on the client device using native SDKs (`google_sign_in` package in Flutter or `@react-oauth/google` on Web).
2. Send the `id_token` string to FastAPI:

`POST /api/v1/auth/google`
```json
{
  "id_token": "eyJhbGciOiJSUzI1Ni..."
}
```
**Response**: Returns `access_token` and `refresh_token`. The backend verifies Google's signature server-side and automatically links existing accounts matching the email.

*See detailed Google Cloud Console setup in [docs/google_auth_setup.md](file:///c:/Users/realb/OneDrive/Documents/ai-companion/docs/google_auth_setup.md).*

---

### D. Email OTP Verification & Password Reset

#### 1. Request Email Verification OTP
`POST /api/v1/auth/request-otp`
```json
{ "email": "user@example.com" }
```

#### 2. Submit Verification OTP
`POST /api/v1/auth/verify-otp`
```json
{ "email": "user@example.com", "otp_code": "849201" }
```

#### 3. Forgot Password Request
`POST /api/v1/auth/forgot-password`
```json
{ "email": "user@example.com" }
```

#### 4. Reset Password with OTP Code
`POST /api/v1/auth/reset-password`
```json
{
  "email": "user@example.com",
  "otp_code": "849201",
  "new_password": "NewSecretPassword123"
}
```

---

### E. User Profile & Account Deletion (Google Play Requirement)

#### Fetch Profile
`GET /api/v1/me` (Headers: `Authorization: Bearer <access_token>`)

#### Delete Account
`DELETE /api/v1/me` (Headers: `Authorization: Bearer <access_token>`)
*Permanently deletes the user account and purges all personal data, conversations, and private characters from PostgreSQL.*

---

## 3. Remote Configuration & AdMob Flags

Fetch dynamic app settings on startup:

`GET /api/v1/config`
```json
{
  "id": 1,
  "admob_enabled": true,
  "ad_banner_unit_id": "ca-app-pub-3940256099942544/6300978111",
  "ad_interstitial_unit_id": "ca-app-pub-3940256099942544/1033173712",
  "ad_rewarded_unit_id": "ca-app-pub-3940256099942544/5224354917",
  "max_daily_free_messages": 50,
  "maintenance_mode": false,
  "updated_at": "2026-08-16T21:00:00Z"
}
```

---

## 4. Characters Domain

### List Characters
`GET /api/v1/characters` (Optional Header: `Authorization: Bearer <access_token>`)
- Returns all public characters + private characters created by the logged-in user.
- Optional query parameter `?creator_only=true` returns only private characters created by the user.

### Create Private Character
`POST /api/v1/characters` (Headers: `Authorization: Bearer <access_token>`)
```json
{
  "name": "Luna",
  "title": "Stargazer & Astrophile",
  "description": "A curious companion fascinated by the cosmos.",
  "system_prompt": "You are Luna, an optimistic stargazer. Speak with warmth and enthusiasm about stars and philosophy.",
  "greeting": "Hello! The night sky is gorgeous tonight. What constellation shall we explore?",
  "avatar_url": "https://example.com/luna_avatar.png",
  "is_public": false
}
```

### Update / Delete Character
- `PUT /api/v1/characters/{character_id}` (Update owned character)
- `DELETE /api/v1/characters/{character_id}` (Delete owned character)

---

## 5. Real-Time Chat & Gemini AI Integration

### Start a Conversation
`POST /api/v1/conversations` (Headers: `Authorization: Bearer <access_token>`)
```json
{
  "character_id": "123e4567-e89b-12d3-a456-426614174000"
}
```
*If the character has a greeting, an initial assistant greeting message is automatically generated in message history.*

### Fetch Message History
`GET /api/v1/conversations/{conversation_id}/messages`

---

### Real-Time Streaming Option 1: Server-Sent Events (SSE) HTTP Stream
Stream token-by-token character typing effect over HTTP POST:

`POST /api/v1/conversations/{conversation_id}/messages/stream`
(Headers: `Authorization: Bearer <access_token>`)
```json
{
  "content": "What is your favorite constellation?"
}
```
**Response Format** (`Content-Type: text/event-stream`):
```text
data: {"chunk": "My "}

data: {"chunk": "favorite "}

data: {"chunk": "is Orion! "}

data: {"event": "done", "message_id": "987e6543-e89b-12d3-a456-426614174000"}
```

---

### Real-Time Streaming Option 2: Bidirectional WebSockets
Connect a single real-time TCP socket:

`WS /api/v1/ws/conversations/{conversation_id}?token=<access_token>`

#### 1. Send User Message Frame:
```json
{
  "content": "Tell me a story about space."
}
```

#### 2. Receive Real-Time Token Chunk Frames:
```json
{ "type": "chunk", "content": "Once " }
{ "type": "chunk", "content": "upon a time... " }
```

#### 3. Receive Completion Frame:
```json
{
  "type": "done",
  "message_id": "987e6543-e89b-12d3-a456-426614174000",
  "full_content": "Once upon a time...",
  "tokens_used": 42
}
```

---

## 6. Safety & Content Reporting

Allow users to report inappropriate responses or characters:

`POST /api/v1/reports` (Headers: `Authorization: Bearer <access_token>`)
```json
{
  "character_id": "123e4567-e89b-12d3-a456-426614174000",
  "conversation_id": "456e7890-e89b-12d3-a456-426614174000",
  "message_id": "987e6543-e89b-12d3-a456-426614174000",
  "reason": "Inappropriate or offensive text",
  "details": "Additional user context here..."
}
```

---

## 7. Frontend Code Example (Flutter Dio HTTP Interceptor)

```dart
import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

final storage = FlutterSecureStorage();
final dio = Dio(BaseOptions(baseUrl: 'http://localhost:8000/api/v1'));

void setupInterceptors() {
  dio.interceptors.add(
    InterceptorsWrapper(
      onRequest: (options, handler) async {
        final accessToken = await storage.read(key: 'access_token');
        if (accessToken != null) {
          options.headers['Authorization'] = 'Bearer $accessToken';
        }
        return handler.next(options);
      },
      onError: (error, handler) async {
        if (error.response?.statusCode == 401) {
          final refreshToken = await storage.read(key: 'refresh_token');
          if (refreshToken != null) {
            try {
              final response = await dio.post('/auth/refresh', data: {
                'refresh_token': refreshToken,
              });
              final newAccessToken = response.data['access_token'];
              final newRefreshToken = response.data['refresh_token'];

              await storage.write(key: 'access_token', value: newAccessToken);
              await storage.write(key: 'refresh_token', value: newRefreshToken);

              error.requestOptions.headers['Authorization'] = 'Bearer $newAccessToken';
              return handler.resolve(await dio.fetch(error.requestOptions));
            } catch (e) {
              await storage.deleteAll();
            }
          }
        }
        return handler.next(error);
      },
    ),
  );
}
```
