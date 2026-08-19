from typing import Any, Dict, Optional
from app.models.character import Character
from app.models.guest import GuestSession
from app.models.user import User


class CharacterAccessPolicy:
    @staticmethod
    def evaluate(
        character: Character,
        user: Optional[User] = None,
        guest_session: Optional[GuestSession] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate access permission for a character based on user or guest identity.
        Returns dict:
        - allowed (bool)
        - access_code (str: GUEST_ALLOWED, LOGIN_REQUIRED, ALLOWED, VIP_REQUIRED, INACTIVE)
        - locked (bool)
        - reason (str)
        """
        if not character.is_active:
            return {
                "allowed": False,
                "access_code": "INACTIVE",
                "locked": True,
                "reason": "Character is currently inactive.",
            }

        # Anonymous Guest Evaluation
        if not user:
            if character.is_featured or character.access_level == "GUEST_ALLOWED":
                return {
                    "allowed": True,
                    "access_code": "GUEST_ALLOWED",
                    "locked": False,
                    "reason": "Featured character unlocked for guest trial.",
                }
            return {
                "allowed": False,
                "access_code": "LOGIN_REQUIRED",
                "locked": True,
                "reason": "Sign up or log in to unlock this character.",
            }

        # Registered User Evaluation
        if character.access_level in ["PREMIUM", "VIP_REQUIRED"] and not user.is_premium and not user.is_superuser:
            return {
                "allowed": False,
                "access_code": "VIP_REQUIRED",
                "locked": True,
                "reason": "VIP subscription required for premium characters.",
            }

        return {
            "allowed": True,
            "access_code": "ALLOWED",
            "locked": False,
            "reason": "Full character access granted.",
        }
