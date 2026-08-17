# Spaceship SMTP Email & OTP Verification Guide

This guide details how Spaceship custom domain email (`contact@bayajitislam.com`) is configured to send OTP verification codes and handle password resets.

---

## 1. Spaceship SMTP Credentials

Configure your `backend/.env` file with your Spaceship email settings:

```env
# Spaceship SMTP Configuration
SMTP_HOST=mail.spaceship.com
SMTP_PORT=587
SMTP_USER=contact@bayajitislam.com
SMTP_PASSWORD=your_actual_spaceship_email_password
EMAILS_FROM_EMAIL=contact@bayajitislam.com
EMAILS_FROM_NAME="AI Companion"
```

---

## 2. Local Development Console Mode

When developing locally without setting a live `SMTP_PASSWORD`:
- The backend automatically detects missing/placeholder credentials.
- It intercepts email delivery and prints the 6-digit OTP code directly to your terminal console:
  ```text
  =======================================================
  📧 [DEV EMAIL SIMULATOR] To: user@example.com
  📧 Subject: Your Verification OTP
  🔑 OTP Code: 849201
  =======================================================
  ```
- This allows full local testing without requiring external network SMTP requests!

---

## 3. Available Endpoints

### A. Email Verification (OTP)
1. **Request OTP Code**:
   `POST /api/v1/auth/request-otp`
   ```json
   { "email": "user@example.com" }
   ```
2. **Verify OTP Code**:
   `POST /api/v1/auth/verify-otp`
   ```json
   { "email": "user@example.com", "otp_code": "849201" }
   ```
   *Response*: Sets `is_verified = true` on the user record.

---

### B. Password Reset
1. **Request Password Reset Code**:
   `POST /api/v1/auth/forgot-password`
   ```json
   { "email": "user@example.com" }
   ```
2. **Submit New Password with OTP**:
   `POST /api/v1/auth/reset-password`
   ```json
   {
     "email": "user@example.com",
     "otp_code": "849201",
     "new_password": "NewSecretPassword123"
   }
   ```
   *Response*: Re-hashes password with **Argon2id** and invalidates the used OTP code.
