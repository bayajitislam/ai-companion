import pytest
from app.core.ad_policy import AdEligibilityPolicy
from app.models.config import AppConfig
from app.models.user import User


def test_admob_disabled_returns_no_ad():
    """Verify that when admob_enabled is False, no ad is served."""
    config = AppConfig(admob_enabled=False, interstitial_ad_frequency=10)
    user = User(email="free@example.com", is_premium=False)

    eval_res = AdEligibilityPolicy.evaluate_interstitial(
        user_message_count=10, user=user, config=config
    )
    assert eval_res["show_ad"] is False


def test_vip_user_always_excluded_from_ads():
    """Verify VIP/Premium user is excluded from ads even on 10th message."""
    config = AppConfig(admob_enabled=True, interstitial_ad_frequency=10, ad_interstitial_unit_id="ca-app-pub-test")
    vip_user = User(email="vip@example.com", is_premium=True)

    eval_res = AdEligibilityPolicy.evaluate_interstitial(
        user_message_count=10, user=vip_user, config=config
    )
    assert eval_res["show_ad"] is False


def test_ad_frequency_threshold_triggers_ad():
    """Verify free user reaching the 10th message gets show_ad = True with ad_unit_id."""
    config = AppConfig(admob_enabled=True, interstitial_ad_frequency=10, ad_interstitial_unit_id="ca-app-pub-test")
    free_user = User(email="free@example.com", is_premium=False)

    eval_res = AdEligibilityPolicy.evaluate_interstitial(
        user_message_count=10, user=free_user, config=config
    )
    assert eval_res["show_ad"] is True
    assert eval_res["ad_unit_id"] == "ca-app-pub-test"


def test_ad_frequency_non_threshold():
    """Verify free user on 5th message (non-threshold) gets show_ad = False."""
    config = AppConfig(admob_enabled=True, interstitial_ad_frequency=10, ad_interstitial_unit_id="ca-app-pub-test")
    free_user = User(email="free@example.com", is_premium=False)

    eval_res = AdEligibilityPolicy.evaluate_interstitial(
        user_message_count=5, user=free_user, config=config
    )
    assert eval_res["show_ad"] is False
