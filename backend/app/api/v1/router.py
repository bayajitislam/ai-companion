from fastapi import APIRouter
from app.api.v1.endpoints import admin, ads, auth, characters, config, conversations, guest, health, me, notifications, payments, reports, uploads, websocket

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(guest.router, prefix="/guest", tags=["guest"])
api_router.include_router(me.router, tags=["users"])
api_router.include_router(characters.router, prefix="/characters", tags=["characters"])
api_router.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
api_router.include_router(config.router, prefix="/config", tags=["config"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(uploads.router, prefix="/uploads", tags=["uploads"])
api_router.include_router(ads.router, prefix="/ads", tags=["ads"])
api_router.include_router(payments.router, prefix="/payments", tags=["payments"])
api_router.include_router(websocket.router, prefix="/ws", tags=["websocket"])
api_router.include_router(notifications.router, tags=["notifications"])
