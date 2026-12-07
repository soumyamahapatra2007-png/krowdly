from pydantic import BaseModel


class RecommendedTime(BaseModel):
    start_hour: int
    end_hour: int
    average_occupancy_percent: int


class RecommendationResponse(BaseModel):
    available: bool
    message: str
    times: list[RecommendedTime]
