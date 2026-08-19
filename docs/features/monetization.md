# Feature Specification — Monetization & AdMob Remote Config

---

## 1. V1 Monetization Strategy

- **AdMob Integration**:
  - Banner Ads: Displayed at bottom of character gallery & profile screen.
  - Interstitial Ads: Triggered periodically based on `AppConfig.interstitial_ad_frequency` (Default: Every 10 messages).
- **VIP Tier (`is_premium`)**:
  - Premium subscribers bypass all AdMob ads.
  - Exclusive access to `VIP_REQUIRED` character companions.
