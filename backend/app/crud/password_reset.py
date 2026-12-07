from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.password_reset import PasswordResetCode


async def invalidate_user_reset_codes(db: AsyncSession, user_id: int) -> None:
    await db.execute(
        update(PasswordResetCode)
        .where(
            PasswordResetCode.user_id == user_id,
            PasswordResetCode.used.is_(False),
        )
        .values(used=True)
    )


async def get_latest_active_reset_code(
    db: AsyncSession, user_id: int
) -> PasswordResetCode | None:
    result = await db.execute(
        select(PasswordResetCode)
        .where(
            PasswordResetCode.user_id == user_id,
            PasswordResetCode.used.is_(False),
            PasswordResetCode.expires_at > datetime.now(timezone.utc),
        )
        .order_by(PasswordResetCode.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()
