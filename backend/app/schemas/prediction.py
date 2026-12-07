from pydantic import BaseModel


class PredictionWindow(BaseModel):
    start_hour: int
    end_hour: int
    average_occupancy_percent: int
    crowd_level: str
    is_open: bool = True
    sample_count: int = 0
    data_source: str


class SmartPredictionResponse(BaseModel):
    available: bool
    message: str
    category_type: str
    is_open_now: bool
    current_occupancy_percent: int | None
    estimated_wait_minutes: int | None
    wait_method: str
    data_quality: str
    confidence_percent: int
    next_hours: list[PredictionWindow]
    busy_periods: list[PredictionWindow]
    quiet_periods: list[PredictionWindow]
    recommended_times: list[PredictionWindow]
    historical_peak_hours: list[PredictionWindow]
    historical_quiet_hours: list[PredictionWindow]
