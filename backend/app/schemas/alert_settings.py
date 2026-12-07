from pydantic import BaseModel, Field


class SecurityAlertSettingsInput(BaseModel):
    enabled: bool = False
    after_hours_enabled: bool = False
    occupancy_threshold_percent: int = Field(ge=1, le=100)
    grace_period_minutes: int = Field(default=10, ge=0, le=180)
    required_confirmed_frames: int = Field(default=3, ge=1, le=300)
    empty_frames_to_clear: int = Field(default=3, ge=1, le=30)
    sms_enabled: bool = True


class SecurityAlertSettingsResponse(SecurityAlertSettingsInput):
    id: int
    business_id: int
