from slowapi import Limiter
from slowapi.util import get_remote_address
from app.core.config import settings

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["1000/minute"],
    enabled=False if settings.ENVIRONMENT == "testing" else True,
)
limiter.enabled = False if settings.ENVIRONMENT == "testing" else True
