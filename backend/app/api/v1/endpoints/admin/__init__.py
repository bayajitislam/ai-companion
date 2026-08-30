"""Admin sub-package: assembles all domain-focused admin sub-routers into a
single combined router. The parent router.py mounts this at prefix='/admin',
so all existing API URLs remain unchanged.
"""
from fastapi import APIRouter

from .ads import router as ads_router
from .analytics import router as analytics_router
from .characters import router as characters_router
from .config import router as config_router
from .dashboard import router as dashboard_router
from .notifications import router as notifications_router
from .payments import router as payments_router
from .security import router as security_router
from .subscriptions import router as subscriptions_router
from .users import router as users_router
from .featured_characters import router as featured_characters_router
from .banners import router as banners_router
from .home_settings import router as home_settings_router
from .ai_keys import router as ai_keys_router

router = APIRouter()

router.include_router(dashboard_router)
router.include_router(config_router)
router.include_router(ai_keys_router, tags=["admin-ai-keys"])
router.include_router(analytics_router)
router.include_router(payments_router)
router.include_router(subscriptions_router, prefix="/subscriptions", tags=["admin-subscriptions"])
router.include_router(ads_router, prefix="/ads", tags=["admin-ads"])
router.include_router(security_router)
router.include_router(users_router)
router.include_router(characters_router)
router.include_router(notifications_router)
router.include_router(featured_characters_router, prefix="/featured-characters", tags=["admin-featured-characters"])
router.include_router(featured_characters_router, prefix="/home/featured-characters", tags=["admin-featured-characters"])
router.include_router(banners_router, prefix="/banners", tags=["admin-banners"])
router.include_router(home_settings_router, tags=["admin-home-settings"])

