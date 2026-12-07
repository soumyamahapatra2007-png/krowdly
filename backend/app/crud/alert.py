
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert
from app.schemas.alert import AlertCreate


async def create_alert(
    db: AsyncSession,
    business_id: int,
    alert_in: AlertCreate,
) -> Alert:
    alert = Alert(
        business_id=business_id,
        alert_type=alert_in.alert_type,
        message=alert_in.message,
    )

    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    return alert


async def get_alerts_by_business(
    db: AsyncSession,
    business_id: int,
) -> list[Alert]:
    result = await db.execute(
        select(Alert)
        .where(Alert.business_id == business_id)
        .order_by(Alert.created_at.desc())
    )

    return list(result.scalars().all())
