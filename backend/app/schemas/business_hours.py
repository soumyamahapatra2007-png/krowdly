from datetime import time

from pydantic import BaseModel, Field, model_validator


class BusinessHoursInput(BaseModel):
    day_of_week: int = Field(ge=0, le=6)
    is_closed: bool = False
    opens_at: time | None = None
    closes_at: time | None = None

    @model_validator(mode="after")
    def validate_times(self):
        if not self.is_closed and (
            self.opens_at is None or self.closes_at is None
        ):
            raise ValueError(
                "Opening and closing times are required for open days"
            )

        if (
            not self.is_closed
            and self.opens_at is not None
            and self.closes_at is not None
            and self.opens_at >= self.closes_at
        ):
            raise ValueError(
                "Closing time must be later than opening time"
            )

        if self.is_closed:
            self.opens_at = None
            self.closes_at = None

        return self


class BusinessHoursResponse(BusinessHoursInput):
    id: int
    business_id: int
