# Google Sign-In Setup & Client Integration Guide

This guide explains how to set up Google Cloud Console credentials and integrate Google Sign-In with FastAPI in **Flutter (mobile)** and **Web (Next.js/React)** applications.

---

## 1. Google Cloud Console Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project named `AI Companion`.
3. Navigate to **APIs & Services** -> **OAuth consent screen**:
   - Select **User Type**: External.
   - Fill in App Name, User Support Email, and Developer Contact Email.
   - Save and continue.
4. Navigate to **APIs & Services** -> **Credentials**:
   - **Create Web Client ID** (used for backend server & web apps):
     - Name: `Web / Backend Client`
     - Authorized JavaScript Origins: `http://localhost:3000`, `http://localhost:8000`
     - Note the generated **Client ID**. Set `GOOGLE_CLIENT_ID` in `backend/.env`.
   - **Create Android Client ID** (used for Flutter Android app):
     - Name: `Flutter Android Client`
     - Package Name: `com.example.ai_companion` (or your Flutter package name)
     - SHA-1 Fingerprint: Run `keytool -list -v -keystore ~/.android/debug.keystore -alias androiddebugkey -storepass android -keypass android` in terminal.

---

## 2. Flutter Mobile Integration

### Step A: Add Dependency in `mobile/pubspec.yaml`
```yaml
dependencies:
  google_sign_in: ^6.2.1
  dio: ^5.4.0
```

### Step B: Flutter Sign-In Code Example
```dart
import 'package:google_sign_in/google_sign_in.dart';
import 'package:dio/dio.dart';

final GoogleSignIn _googleSignIn = GoogleSignIn(
  scopes: ['email', 'profile'],
  // serverClientId is required to retrieve the idToken for backend verification!
  serverClientId: 'YOUR_WEB_CLIENT_ID.apps.googleusercontent.com',
);

Future<void> signInWithGoogle() async {
  try {
    final GoogleSignInAccount? googleUser = await _googleSignIn.signIn();
    if (googleUser == null) return; // User cancelled

    final GoogleSignInAuthentication googleAuth = await googleUser.authentication;
    final String? idToken = googleAuth.idToken;

    if (idToken != null) {
      final dio = Dio();
      final response = await dio.post(
        'http://10.0.2.2:8000/api/v1/auth/google', // 10.0.2.2 for Android emulator
        data: {'id_token': idToken},
      );

      final String accessToken = response.data['access_token'];
      final String refreshToken = response.data['refresh_token'];
      print('Logged in successfully! Token: $accessToken');
    }
  } catch (e) {
    print('Google Sign In Error: $e');
  }
}
```

---

## 3. Web App (Next.js / React) Integration

### Step A: Install `@react-oauth/google`
```bash
npm install @react-oauth/google
```

### Step B: Web Sign-In Code Example
```tsx
import { GoogleOAuthProvider, GoogleLogin } from '@react-oauth/google';
import axios from 'axios';

export default function App() {
  const handleGoogleSuccess = async (credentialResponse: any) => {
    const idToken = credentialResponse.credential;
    const res = await axios.post('http://localhost:8000/api/v1/auth/google', {
      id_token: idToken,
    });
    console.log('Access Token:', res.data.access_token);
    console.log('Refresh Token:', res.data.refresh_token);
  };

  return (
    <GoogleOAuthProvider clientId="YOUR_WEB_CLIENT_ID.apps.googleusercontent.com">
      <GoogleLogin
        onSuccess={handleGoogleSuccess}
        onError={() => console.log('Login Failed')}
      />
    </GoogleOAuthProvider>
  );
}
```

---

## 4. Automatic Token Refresh Interceptor (Dio in Flutter)

```dart
dio.interceptors.add(
  InterceptorsWrapper(
    onError: (DioException error, handler) async {
      if (error.response?.statusCode == 401) {
        // Exchange refresh token for fresh access token
        final newTokens = await dio.post(
          'http://localhost:8000/api/v1/auth/refresh',
          data: {'refresh_token': savedRefreshToken},
        );
        // Save new access token & retry original request
      }
      return handler.next(error);
    },
  ),
);
```
