import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class SystemErrorLogResponse(BaseModel):
    id: uuid.UUID
    error_type: str
    severity: str
    source: str
    message: str
    user_email: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
