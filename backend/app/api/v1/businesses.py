
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.crud.business import (
    create_business,
    delete_business,
    get_business_by_id,
    get_businesses,
    get_businesses_by_owner,
    update_business,
)
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.business import (
    BusinessCreate,
    BusinessResponse,
    BusinessUpdate,
)
from app.api.v1.owner_access import verify_business_owner


router = APIRouter(prefix="/businesses", tags=["Businesses"])


@router.post(
    "/",
    response_model=BusinessResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_business(
    business_in: BusinessCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != UserRole.BUSINESS_OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only business owners can register businesses",
        )

    return await create_business(
        db,
        business_in,
        current_user.id,
    )


@router.get("/", response_model=list[BusinessResponse])
async def list_businesses(
    db: AsyncSession = Depends(get_db),
):
    return await get_businesses(db)


@router.get("/mine", response_model=list[BusinessResponse])
async def my_businesses(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != UserRole.BUSINESS_OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only business owners can view managed businesses",
        )

    return await get_businesses_by_owner(db, current_user.id)


@router.patch("/{business_id}", response_model=BusinessResponse)
async def edit_business(
    business_id: int,
    business_in: BusinessUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    business = await verify_business_owner(business_id, current_user, db)
    return await update_business(db, business, business_in)


@router.delete(
    "/{business_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_business(
    business_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    business = await verify_business_owner(business_id, current_user, db)
    await delete_business(db, business)


@router.get("/{business_id}", response_model=BusinessResponse)
async def business_details(
    business_id: int,
    db: AsyncSession = Depends(get_db),
):
    business = await get_business_by_id(db, business_id)

    if business is None or not business.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found",
        )

    return business
