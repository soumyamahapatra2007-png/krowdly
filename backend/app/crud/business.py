
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert
from app.models.alert_settings import SecurityAlertSettings
from app.models.after_hours import (
    AfterHoursCameraState,
    SecurityScheduleException,
    SecurityTrustedWindow,
)
from app.models.business import Business
from app.models.business_hours import BusinessHours
from app.models.camera import Camera
from app.models.occupancy import OccupancyRecord
from app.models.service import Service
from app.models.operations_profile import BusinessOperationsProfile
from app.schemas.business import BusinessCreate, BusinessUpdate


async def create_business(
    db: AsyncSession,
    business_in: BusinessCreate,
    owner_id: int,
) -> Business:
    business = Business(
        **business_in.model_dump(),
        owner_id=owner_id,
    )

    db.add(business)
    await db.commit()
    await db.refresh(business)

    return business


async def get_business_by_id(
    db: AsyncSession,
    business_id: int,
) -> Business | None:
    result = await db.execute(
        select(Business).where(Business.id == business_id)
    )
    return result.scalar_one_or_none()


async def get_businesses(
    db: AsyncSession,
) -> list[Business]:
    result = await db.execute(
        select(Business).where(Business.is_active.is_(True))
    )
    return list(result.scalars().all())


async def get_businesses_in_bounding_box(
    db: AsyncSession,
    min_latitude: float,
    max_latitude: float,
    min_longitude: float,
    max_longitude: float,
) -> list[Business]:
    result = await db.execute(
        select(Business).where(
            Business.is_active.is_(True),
            Business.latitude.is_not(None),
            Business.longitude.is_not(None),
            Business.latitude.between(min_latitude, max_latitude),
            Business.longitude.between(
                min_longitude,
                max_longitude,
            ),
        )
    )
    return list(result.scalars().all())


async def get_businesses_by_owner(
    db: AsyncSession,
    owner_id: int,
) -> list[Business]:
    result = await db.execute(
        select(Business).where(Business.owner_id == owner_id)
    )
    return list(result.scalars().all())


async def update_business(
    db: AsyncSession,
    business: Business,
    business_in: BusinessUpdate,
) -> Business:
    for field, value in business_in.model_dump(
        exclude_unset=True
    ).items():
        setattr(business, field, value)

    await db.commit()
    await db.refresh(business)

    return business


async def delete_business_data(
    db: AsyncSession,
    business_ids: list[int],
) -> None:
    if not business_ids:
        return

    for model in (
        AfterHoursCameraState,
        SecurityScheduleException,
        SecurityTrustedWindow,
        SecurityAlertSettings,
        Alert,
        Camera,
        OccupancyRecord,
        BusinessHours,
        Service,
        BusinessOperationsProfile,
    ):
        await db.execute(
            delete(model).where(model.business_id.in_(business_ids))
        )

    await db.execute(
        delete(Business).where(Business.id.in_(business_ids))
    )


async def delete_business(
    db: AsyncSession,
    business: Business,
) -> None:
    await delete_business_data(db, [business.id])
    await db.commit()
