
from pydantic import BaseModel, ConfigDict
from datetime import datetime


class AuditLogResponse(BaseModel):
    id: int
    user_id: int
    action: str
    entity_type: str
    entity_id: int | None
    description: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
