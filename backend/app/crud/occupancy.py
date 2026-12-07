
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.occupancy import OccupancyRecord
from app.schemas.occupancy import OccupancyCreate


async def create_occupancy_record(
    db: AsyncSession,
    business_id: int,
    occupancy_in: OccupancyCreate,
) -> OccupancyRecord:
    values = occupancy_in.model_dump(exclude={"observed_at"})
    if occupancy_in.observed_at is not None:
        values["recorded_at"] = occupancy_in.observed_at

    record = OccupancyRecord(business_id=business_id, **values)

    db.add(record)
    await db.commit()
    await db.refresh(record)

    return record


async def get_latest_occupancy(
    db: AsyncSession,
    business_id: int,
) -> OccupancyRecord | None:
    result = await db.execute(
        select(OccupancyRecord)
        .where(OccupancyRecord.business_id == business_id)
        .order_by(OccupancyRecord.recorded_at.desc())
        .limit(1)
    )

    return result.scalar_one_or_none()


async def get_occupancy_history(
    db: AsyncSession,
    business_id: int,
    limit: int = 50,
) -> list[OccupancyRecord]:
    result = await db.execute(
        select(OccupancyRecord)
        .where(OccupancyRecord.business_id == business_id)
        .order_by(OccupancyRecord.recorded_at.desc())
        .limit(limit)
    )

    return list(result.scalars().all())
