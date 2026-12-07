from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.owner_access import verify_business_owner
from app.core.deps import get_current_user
from app.crud.business import get_business_by_id
from app.crud.business_hours import (
    get_business_hours,
    replace_business_hours,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.business_hours import (
    BusinessHoursInput,
    BusinessHoursResponse,
)


router = APIRouter(prefix="/businesses", tags=["Business Hours"])


@router.get(
    "/{business_id}/hours",
    response_model=list[BusinessHoursResponse],
)
async def read_business_hours(
    business_id: int,
    db: AsyncSession = Depends(get_db),
):
    business = await get_business_by_id(db, business_id)

    if business is None or not business.is_active:
        raise HTTPException(status_code=404, detail="Business not found")

    return await get_business_hours(db, business_id)


@router.put(
    "/{business_id}/hours",
    response_model=list[BusinessHoursResponse],
)
async def update_business_hours(
    business_id: int,
    hours_in: list[BusinessHoursInput],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)

    if len(hours_in) != 7 or {
        entry.day_of_week for entry in hours_in
    } != set(range(7)):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide exactly one hours entry for every day of the week",
        )

    return await replace_business_hours(db, business_id, hours_in)

