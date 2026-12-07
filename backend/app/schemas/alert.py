
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AlertCreate(BaseModel):
    alert_type: str
    message: str


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    alert_type: str
    message: str
    status: str
    created_at: datetime
    camera_id: int | None = None
    event_key: str | None = None
    detected_at: datetime | None = None
    notification_status: str = "not_sent"
    notification_provider_message_id: str | None = None
    notification_error: str | None = None
