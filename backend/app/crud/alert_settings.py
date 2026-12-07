from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert_settings import SecurityAlertSettings
from app.schemas.alert_settings import SecurityAlertSettingsInput


async def get_alert_settings(
    db: AsyncSession,
    business_id: int,
) -> SecurityAlertSettings | None:
    result = await db.execute(
        select(SecurityAlertSettings).where(
            SecurityAlertSettings.business_id == business_id
        )
    )
    return result.scalar_one_or_none()


async def upsert_alert_settings(
    db: AsyncSession,
    business_id: int,
    settings_in: SecurityAlertSettingsInput,
) -> SecurityAlertSettings:
    settings = await get_alert_settings(db, business_id)

    if settings is None:
        settings = SecurityAlertSettings(
            business_id=business_id,
            **settings_in.model_dump(),
        )
        db.add(settings)
    else:
        for field, value in settings_in.model_dump().items():
            setattr(settings, field, value)

    await db.commit()
    await db.refresh(settings)
    return settings
