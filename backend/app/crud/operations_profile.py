from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.operations_profile import BusinessOperationsProfile
from app.schemas.operations_profile import OperationsProfileInput


async def get_operations_profile(
    db: AsyncSession, business_id: int
) -> BusinessOperationsProfile | None:
    result = await db.execute(
        select(BusinessOperationsProfile).where(
            BusinessOperationsProfile.business_id == business_id
        )
    )
    return result.scalar_one_or_none()


async def upsert_operations_profile(
    db: AsyncSession,
    business_id: int,
    profile_type: str,
    profile_in: OperationsProfileInput,
) -> BusinessOperationsProfile:
    profile = await get_operations_profile(db, business_id)
    values = profile_in.model_dump()
    if profile is None:
        profile = BusinessOperationsProfile(
            business_id=business_id,
            profile_type=profile_type,
            **values,
        )
        db.add(profile)
    else:
        profile.profile_type = profile_type
        for field, value in values.items():
            setattr(profile, field, value)

    await db.commit()
    await db.refresh(profile)
    return profile
