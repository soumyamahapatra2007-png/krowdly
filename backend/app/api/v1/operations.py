from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.owner_access import verify_business_owner
from app.core.deps import get_current_user
from app.crud.business import get_business_by_id
from app.crud.business_hours import get_business_hours
from app.crud.occupancy import get_occupancy_history
from app.crud.operations_profile import (
    get_operations_profile,
    upsert_operations_profile,
)
from app.crud.service import get_services_by_business
from app.db.session import get_db
from app.models.user import User
from app.schemas.operations_profile import (
    OperationsProfileInput,
    OperationsProfileResponse,
)
from app.schemas.prediction import SmartPredictionResponse
from app.services.waiting_time import build_smart_prediction, category_type


router = APIRouter(prefix="/businesses", tags=["Waiting Time & Predictions"])


def _validate_profile(category: str, profile: OperationsProfileInput) -> None:
    kind = category_type(category)
    required_by_type = {
        "salon": {
            "employees_count": profile.employees_count,
            "available_employees": profile.available_employees,
            "service_stations": profile.service_stations,
            "haircut_duration_minutes": profile.haircut_duration_minutes,
            "beard_duration_minutes": profile.beard_duration_minutes,
            "other_service_duration_minutes": profile.other_service_duration_minutes,
        },
        "restaurant": {
            "seating_capacity": profile.seating_capacity,
            "table_count": profile.table_count,
            "dining_duration_minutes": profile.dining_duration_minutes,
            "average_table_turnover_per_hour": profile.average_table_turnover_per_hour,
        },
        "other": {
            "service_capacity": profile.service_capacity,
            "available_service_capacity": profile.available_service_capacity,
            "default_service_duration_minutes": profile.default_service_duration_minutes,
        },
    }[kind]
    missing = [field for field, value in required_by_type.items() if value is None]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Complete these {kind} settings: {', '.join(missing)}",
        )
    if (
        profile.available_employees is not None
        and profile.employees_count is not None
        and profile.available_employees > profile.employees_count
    ):
        raise HTTPException(
            status_code=422,
            detail="Available employees cannot exceed total employees",
        )
    if (
        profile.available_service_capacity is not None
        and profile.service_capacity is not None
        and profile.available_service_capacity > profile.service_capacity
    ):
        raise HTTPException(
            status_code=422,
            detail="Available service capacity cannot exceed total service capacity",
        )
    if (
        profile.table_count is not None
        and profile.seating_capacity is not None
        and profile.table_count > profile.seating_capacity
    ):
        raise HTTPException(
            status_code=422,
            detail="Table count cannot exceed seating capacity",
        )


@router.get(
    "/{business_id}/operations-profile",
    response_model=OperationsProfileResponse | None,
)
async def read_operations_profile(
    business_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    return await get_operations_profile(db, business_id)


@router.put(
    "/{business_id}/operations-profile",
    response_model=OperationsProfileResponse,
)
async def save_operations_profile(
    business_id: int,
    profile_in: OperationsProfileInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    business = await verify_business_owner(business_id, current_user, db)
    _validate_profile(business.category, profile_in)
    return await upsert_operations_profile(
        db, business_id, category_type(business.category), profile_in
    )


@router.get(
    "/{business_id}/smart-predictions",
    response_model=SmartPredictionResponse,
)
async def smart_predictions(
    business_id: int,
    db: AsyncSession = Depends(get_db),
):
    business = await get_business_by_id(db, business_id)
    if business is None or not business.is_active:
        raise HTTPException(status_code=404, detail="Business not found")

    profile = await get_operations_profile(db, business_id)
    history = await get_occupancy_history(db, business_id, limit=500)
    hours = await get_business_hours(db, business_id)
    services = await get_services_by_business(db, business_id)
    return build_smart_prediction(
        business, profile, history, hours, services
    )
