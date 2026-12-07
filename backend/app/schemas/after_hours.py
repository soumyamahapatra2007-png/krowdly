from datetime import date, datetime, time

from pydantic import BaseModel, Field, model_validator


class SecurityScheduleExceptionInput(BaseModel):
    exception_date: date
    label: str = Field(min_length=1, max_length=100)
    is_closed: bool = True
    opens_at: time | None = None
    closes_at: time | None = None
    enabled: bool = True

    @model_validator(mode="after")
    def validate_times(self):
        if self.is_closed:
            self.opens_at = None
            self.closes_at = None
        elif (
            self.opens_at is None
            or self.closes_at is None
            or self.opens_at >= self.closes_at
        ):
            raise ValueError("Open exceptions require closing time after opening time")
        return self


class SecurityScheduleExceptionResponse(SecurityScheduleExceptionInput):
    id: int
    business_id: int


class SecurityTrustedWindowInput(BaseModel):
    day_of_week: int | None = Field(default=None, ge=0, le=6)
    exception_date: date | None = None
    label: str = Field(min_length=1, max_length=100)
    starts_at: time
    ends_at: time
    enabled: bool = True

    @model_validator(mode="after")
    def validate_scope_and_times(self):
        if self.day_of_week is None and self.exception_date is None:
            raise ValueError("Choose a weekday or a specific date")
        if self.day_of_week is not None and self.exception_date is not None:
            raise ValueError("Choose either a weekday or a specific date")
        if self.starts_at >= self.ends_at:
            raise ValueError("Trusted-window end time must be later than start time")
        return self


class SecurityTrustedWindowResponse(SecurityTrustedWindowInput):
    id: int
    business_id: int


class AfterHoursObservationInput(BaseModel):
    camera_id: int = Field(gt=0)
    person_count: int = Field(ge=0, le=100_000)
    confirmed_frames: int = Field(default=1, ge=0, le=10_000)
    observed_at: datetime | None = None


class AfterHoursObservationResponse(BaseModel):
    triggered: bool
    duplicate_suppressed: bool = False
    is_after_hours: bool
    reason: str
    alert_id: int | None = None
    notification_status: str | None = None
    notification_provider_confirmed: bool = False
