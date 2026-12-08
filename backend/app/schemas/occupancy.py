
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class OccupancyCreate(BaseModel):
    # Do not silently ignore arbitrary fields such as frame, image, or video.
    model_config = ConfigDict(extra="forbid")

    camera_id: int | None = Field(default=None, gt=0)
    people_count: int = Field(ge=0)
    capacity: int = Field(gt=0)
    crowd_level: str = Field(min_length=1, max_length=30)
    estimated_wait_minutes: int = Field(default=0, ge=0, le=24 * 60)
    observed_at: datetime | None = None
    confidence_score: float = Field(default=0.0, ge=0, le=1)
    camera_health: Literal["healthy", "degraded", "offline", "unknown"] = "unknown"
    source: Literal["manual", "ai_video"] = "manual"


class OccupancyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    camera_id: int | None
    people_count: int
    capacity: int
    crowd_level: str
    estimated_wait_minutes: int
    confidence_score: float
    camera_health: str
    source: str
    recorded_at: datetime

