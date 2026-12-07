from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.after_hours import (
    AfterHoursCameraState,
    SecurityScheduleException,
    SecurityTrustedWindow,
)
from app.schemas.after_hours import (
    SecurityScheduleExceptionInput,
    SecurityTrustedWindowInput,
)


async def get_schedule_exceptions(
    db: AsyncSession, business_id: int
) -> list[SecurityScheduleException]:
    result = await db.execute(
        select(SecurityScheduleException)
        .where(SecurityScheduleException.business_id == business_id)
        .order_by(SecurityScheduleException.exception_date.asc())
    )
    return list(result.scalars().all())


async def create_schedule_exception(
    db: AsyncSession,
    business_id: int,
    exception_in: SecurityScheduleExceptionInput,
) -> SecurityScheduleException:
    exception = SecurityScheduleException(
        business_id=business_id, **exception_in.model_dump()
    )
    db.add(exception)
    await db.commit()
    await db.refresh(exception)
    return exception


async def delete_schedule_exception(
    db: AsyncSession, business_id: int, exception_id: int
) -> bool:
    result = await db.execute(
        delete(SecurityScheduleException).where(
            SecurityScheduleException.id == exception_id,
            SecurityScheduleException.business_id == business_id,
        )
    )
    await db.commit()
    return result.rowcount > 0


async def get_trusted_windows(
    db: AsyncSession, business_id: int
) -> list[SecurityTrustedWindow]:
    result = await db.execute(
        select(SecurityTrustedWindow)
        .where(SecurityTrustedWindow.business_id == business_id)
        .order_by(SecurityTrustedWindow.day_of_week.asc())
    )
    return list(result.scalars().all())


async def create_trusted_window(
    db: AsyncSession,
    business_id: int,
    window_in: SecurityTrustedWindowInput,
) -> SecurityTrustedWindow:
    window = SecurityTrustedWindow(
        business_id=business_id, **window_in.model_dump()
    )
    db.add(window)
    await db.commit()
    await db.refresh(window)
    return window


async def delete_trusted_window(
    db: AsyncSession, business_id: int, window_id: int
) -> bool:
    result = await db.execute(
        delete(SecurityTrustedWindow).where(
            SecurityTrustedWindow.id == window_id,
            SecurityTrustedWindow.business_id == business_id,
        )
    )
    await db.commit()
    return result.rowcount > 0


async def get_camera_state(
    db: AsyncSession, business_id: int, camera_id: int
) -> AfterHoursCameraState | None:
    result = await db.execute(
        select(AfterHoursCameraState).where(
            AfterHoursCameraState.business_id == business_id,
            AfterHoursCameraState.camera_id == camera_id,
        )
    )
    return result.scalar_one_or_none()
