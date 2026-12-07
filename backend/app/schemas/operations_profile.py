from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OperationsProfileInput(BaseModel):
    employees_count: int | None = Field(default=None, ge=1)
    available_employees: int | None = Field(default=None, ge=0)
    service_stations: int | None = Field(default=None, ge=1)
    haircut_duration_minutes: int | None = Field(default=None, ge=1, le=480)
    beard_duration_minutes: int | None = Field(default=None, ge=1, le=480)
    other_service_duration_minutes: int | None = Field(default=None, ge=1, le=480)
    seating_capacity: int | None = Field(default=None, ge=1)
    table_count: int | None = Field(default=None, ge=1)
    dining_duration_minutes: int | None = Field(default=None, ge=1, le=720)
    average_table_turnover_per_hour: float | None = Field(default=None, gt=0, le=12)
    service_capacity: int | None = Field(default=None, ge=1)
    available_service_capacity: int | None = Field(default=None, ge=0)
    default_service_duration_minutes: int | None = Field(default=None, ge=1, le=720)


class OperationsProfileResponse(OperationsProfileInput):
    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    profile_type: str
    created_at: datetime
    updated_at: datetime | None
