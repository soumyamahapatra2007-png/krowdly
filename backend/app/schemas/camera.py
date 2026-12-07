
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CameraCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    source_type: str = Field(default="local_worker", min_length=2, max_length=30)
    owner_consent_granted: bool = False


class CameraUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    is_active: bool | None = None


class CameraPermissionInput(BaseModel):
    owner_consent_granted: bool


class CameraHealthInput(BaseModel):
    status: Literal["healthy", "degraded", "offline"]
    observed_at: datetime | None = None


class CameraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    name: str
    source_type: str
    is_active: bool
    status: str
    created_at: datetime
    last_seen_at: datetime | None
    owner_consent_granted: bool
    consent_granted_at: datetime | None
