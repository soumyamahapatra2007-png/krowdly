from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.business import get_business_by_id
from app.crud.occupancy import get_occupancy_history
from app.db.session import get_db
from app.schemas.recommendation import (
    RecommendationResponse,
    RecommendedTime,
)


router = APIRouter(prefix="/businesses", tags=["Recommendations"])


@router.get(
    "/{business_id}/recommendations",
    response_model=RecommendationResponse,
)
async def recommended_visiting_times(
    business_id: int,
    db: AsyncSession = Depends(get_db),
):
    business = await get_business_by_id(db, business_id)

    if business is None or not business.is_active:
        raise HTTPException(status_code=404, detail="Business not found")

    history = await get_occupancy_history(db, business_id, limit=200)

    if not history:
        return RecommendationResponse(
            available=False,
            message="Recommendations will appear after occupancy history is recorded.",
            times=[],
        )

    hour_samples: dict[int, list[float]] = defaultdict(list)

    for record in history:
        capacity = record.capacity or business.capacity
        if capacity <= 0:
            continue
        hour_samples[record.recorded_at.hour].append(
            record.people_count / capacity * 100
        )

    if not hour_samples:
        return RecommendationResponse(
            available=False,
            message="Recommendations are unavailable until valid occupancy history is recorded.",
            times=[],
        )

    ranked_hours = sorted(
        hour_samples,
        key=lambda hour: sum(hour_samples[hour]) / len(hour_samples[hour]),
    )[:3]

    return RecommendationResponse(
        available=True,
        message="Based on the lowest observed occupancy in recent records.",
        times=[
            RecommendedTime(
                start_hour=hour,
                end_hour=(hour + 1) % 24,
                average_occupancy_percent=round(
                    sum(hour_samples[hour]) / len(hour_samples[hour])
                ),
            )
            for hour in ranked_hours
        ],
    )
