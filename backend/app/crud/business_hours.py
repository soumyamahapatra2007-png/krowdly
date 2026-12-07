from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business_hours import BusinessHours
from app.schemas.business_hours import BusinessHoursInput


async def get_business_hours(
    db: AsyncSession,
    business_id: int,
) -> list[BusinessHours]:
    result = await db.execute(
        select(BusinessHours)
        .where(BusinessHours.business_id == business_id)
        .order_by(BusinessHours.day_of_week.asc())
    )
    return list(result.scalars().all())


async def replace_business_hours(
    db: AsyncSession,
    business_id: int,
    hours: list[BusinessHoursInput],
) -> list[BusinessHours]:
    await db.execute(
        delete(BusinessHours).where(
            BusinessHours.business_id == business_id
        )
    )

    db.add_all(
        [
            BusinessHours(
                business_id=business_id,
                **hours_entry.model_dump(),
            )
            for hours_entry in hours
        ]
    )
    await db.commit()
    return await get_business_hours(db, business_id)
