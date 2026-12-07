from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.owner_access import verify_business_owner
from app.core.deps import get_current_user
from app.crud.business import get_business_by_id
from app.crud.service import (
    create_service,
    delete_service,
    get_service,
    get_services_by_business,
    update_service,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.service import (
    ServiceCreate,
    ServiceResponse,
    ServiceUpdate,
)


router = APIRouter(prefix="/businesses", tags=["Services"])


@router.get(
    "/{business_id}/services",
    response_model=list[ServiceResponse],
)
async def list_business_services(
    business_id: int,
    db: AsyncSession = Depends(get_db),
):
    business = await get_business_by_id(db, business_id)

    if business is None or not business.is_active:
        raise HTTPException(status_code=404, detail="Business not found")

    return await get_services_by_business(db, business_id)


@router.post(
    "/{business_id}/services",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_business_service(
    business_id: int,
    service_in: ServiceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    return await create_service(db, business_id, service_in)


@router.patch(
    "/{business_id}/services/{service_id}",
    response_model=ServiceResponse,
)
async def edit_business_service(
    business_id: int,
    service_id: int,
    service_in: ServiceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    service = await get_service(db, service_id)

    if service is None or service.business_id != business_id:
        raise HTTPException(status_code=404, detail="Service not found")

    return await update_service(db, service, service_in)


@router.delete(
    "/{business_id}/services/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_business_service(
    business_id: int,
    service_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    service = await get_service(db, service_id)

    if service is None or service.business_id != business_id:
        raise HTTPException(status_code=404, detail="Service not found")

    await delete_service(db, service)

