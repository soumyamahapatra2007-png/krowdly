
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.business import Business
from app.models.phone_verification import PhoneVerificationCode
from app.crud.business import delete_business_data
from app.models.user import User, UserRole
from app.schemas.user import UserCreate


async def get_user_by_email(
    db: AsyncSession,
    email: str,
) -> User | None:
    result = await db.execute(
        select(User).where(User.email == email)
    )
    return result.scalar_one_or_none()


async def create_user(
    db: AsyncSession,
    user_in: UserCreate,
    role: str = UserRole.CUSTOMER.value,
) -> User:
    user = User(
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        role=role,
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return user


async def delete_user_account(
    db: AsyncSession,
    user: User,
) -> None:
    """Permanently delete a user and any businesses they own."""
    result = await db.execute(
        select(Business.id).where(Business.owner_id == user.id)
    )
    business_ids = list(result.scalars().all())

    if business_ids:
        await delete_business_data(db, business_ids)

    await db.execute(
        delete(PhoneVerificationCode).where(
            PhoneVerificationCode.user_id == user.id
        )
    )

    await db.execute(delete(User).where(User.id == user.id))
    await db.commit()
