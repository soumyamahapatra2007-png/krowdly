from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.business import get_business_by_id
from app.models.business import Business
from app.models.user import User, UserRole


async def verify_business_owner(
    business_id: int,
    current_user: User,
    db: AsyncSession,
) -> Business:
    business = await get_business_by_id(db, business_id)

    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    if (
        current_user.role != UserRole.BUSINESS_OWNER.value
        or business.owner_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot access this business",
        )

    return business
