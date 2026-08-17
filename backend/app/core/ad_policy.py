from typing import Any, Dict, Optional
from app.models.config import AppConfig
from app.models.user import User


class AdEligibilityPolicy:
    @staticmethod
    def evaluate_interstitial(
        user_message_count: int,
        user: Optional[User] = None,
        config: Optional[AppConfig] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate if an interstitial ad should be presented after AI response completion.
        Returns dict:
        - show_ad (bool)
        - reason (str)
        - ad_unit_id (str)
        """
        if not config or not config.admob_enabled:
            return {
                "show_ad": False,
                "reason": "AdMob is disabled in system config.",
                "ad_unit_id": "",
            }

        # VIP or Superuser is ALWAYS excluded from ads
        if user and (user.is_premium or user.is_superuser):
            return {
                "show_ad": False,
                "reason": "VIP or Superuser account excluded from ads.",
                "ad_unit_id": "",
            }

        frequency = config.interstitial_ad_frequency if config else 10
        if frequency <= 0:
            return {
                "show_ad": False,
                "reason": "Interstitial frequency disabled.",
                "ad_unit_id": "",
            }

        # Check frequency threshold
        if user_message_count > 0 and user_message_count % frequency == 0:
            return {
                "show_ad": True,
                "reason": f"Ad threshold reached ({user_message_count} messages).",
                "ad_unit_id": config.ad_interstitial_unit_id or "",
            }

        return {
            "show_ad": False,
            "reason": f"Ad threshold not reached ({user_message_count}/{frequency}).",
            "ad_unit_id": "",
        }
