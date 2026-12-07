
from datetime import datetime, timedelta, timezone
import hashlib
import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.email import send_password_reset_otp
from app.core.sms import send_sms
from app.core.security import verify_password, create_access_token, hash_password
from app.core.deps import get_current_user
from app.crud.password_reset import (
    get_latest_active_reset_code,
    invalidate_user_reset_codes,
)
from app.crud.user import (
    create_user,
    delete_user_account,
    get_user_by_email,
)
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.password_reset import PasswordResetCode
from app.models.phone_verification import PhoneVerificationCode
from app.schemas.user import (
    PasswordResetRequest,
    PasswordResetRequestResponse,
    PasswordResetVerify,
    UserCreate,
    UserResponse,
    PhoneVerificationRequest,
    PhoneVerificationRequestResponse,
    PhoneVerificationVerify,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])

RESET_MESSAGE = (
    "If an account exists for that email, a password reset code has been sent."
)
logger = logging.getLogger(__name__)


def _hash_reset_code(code: str) -> str:
    return hashlib.sha256(
        f"{settings.SECRET_KEY}:{code}".encode("utf-8")
    ).hexdigest()


def _hash_phone_code(code: str) -> str:
    return hashlib.sha256(
        f"{settings.SECRET_KEY}:phone:{code}".encode("utf-8")
    ).hexdigest()


@router.post("/register/customer", response_model=UserResponse)
async def register_customer(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    existing_user = await get_user_by_email(db, user_in.email)

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered",
        )

    return await create_user(
        db,
        user_in,
        UserRole.CUSTOMER.value,
    )


@router.post("/register/owner", response_model=UserResponse)
async def register_owner(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    existing_user = await get_user_by_email(db, user_in.email)

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered",
        )

    return await create_user(
        db,
        user_in,
        UserRole.BUSINESS_OWNER.value,
    )


@router.post("/login")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    # Bound the expensive password-hash verification input before touching the
    # database. Registration and reset use the same 72-character limit.
    if len(form_data.username) > 254 or len(form_data.password) > 72:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await get_user_by_email(db, form_data.username)

    if (
        not user
        or not verify_password(form_data.password, user.hashed_password)
        or not user.is_active
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "role": user.role,
        },
    }


@router.post(
    "/forgot-password",
    response_model=PasswordResetRequestResponse,
)
async def request_password_reset(
    reset_in: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
):
    user = await get_user_by_email(db, reset_in.email)

    if user and user.is_active:
        otp = f"{secrets.randbelow(1_000_000):06d}"
        await invalidate_user_reset_codes(db, user.id)
        db.add(
            PasswordResetCode(
                user_id=user.id,
                code_hash=_hash_reset_code(otp),
                expires_at=datetime.now(timezone.utc)
                + timedelta(minutes=settings.PASSWORD_RESET_OTP_EXPIRE_MINUTES),
            )
        )
        await db.commit()

        if not await send_password_reset_otp(user.email, otp):
            # Keep the response identical for known and unknown addresses so
            # the endpoint cannot be used for account enumeration.
            logger.warning("Password reset delivery is unavailable")

    return PasswordResetRequestResponse(message=RESET_MESSAGE)


@router.post("/reset-password")
async def reset_password(
    reset_in: PasswordResetVerify,
    db: AsyncSession = Depends(get_db),
):
    user = await get_user_by_email(db, reset_in.email)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The reset code is invalid or has expired.",
        )

    reset_code = await get_latest_active_reset_code(db, user.id)
    if reset_code is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The reset code is invalid or has expired.",
        )

    if reset_code.attempts >= settings.PASSWORD_RESET_MAX_ATTEMPTS:
        reset_code.used = True
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Too many incorrect attempts. Request a new code.",
        )

    if not secrets.compare_digest(
        reset_code.code_hash,
        _hash_reset_code(reset_in.otp),
    ):
        reset_code.attempts += 1
        if reset_code.attempts >= settings.PASSWORD_RESET_MAX_ATTEMPTS:
            reset_code.used = True
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The reset code is invalid or has expired.",
        )

    user.hashed_password = hash_password(reset_in.new_password)
    reset_code.used = True
    await db.commit()

    return {"message": "Your password has been reset. You can now sign in."}


@router.get("/me", response_model=UserResponse)
async def current_user(
    user: User = Depends(get_current_user),
):
    return user


@router.post(
    "/me/phone/request-verification",
    response_model=PhoneVerificationRequestResponse,
)
async def request_phone_verification(
    phone_in: PhoneVerificationRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(PhoneVerificationCode).where(
            PhoneVerificationCode.user_id == user.id,
            PhoneVerificationCode.used.is_(False),
        )
    )
    for code in result.scalars().all():
        code.used = True

    otp = f"{secrets.randbelow(1_000_000):06d}"
    user.phone = phone_in.phone.strip()
    user.phone_verified = False
    db.add(
        PhoneVerificationCode(
            user_id=user.id,
            phone=user.phone,
            code_hash=_hash_phone_code(otp),
            expires_at=datetime.now(timezone.utc)
            + timedelta(minutes=settings.PHONE_VERIFICATION_OTP_EXPIRE_MINUTES),
        )
    )
    await db.commit()

    sms_result = await send_sms(
        user.phone,
        f"Krowdly phone verification code: {otp}",
    )
    if sms_result.status == "sent":
        return PhoneVerificationRequestResponse(
            status="sent",
            message="The verification code was sent by the SMS provider.",
        )
    if sms_result.status == "demo":
        return PhoneVerificationRequestResponse(
            status="demo",
            message="Demo mode: no SMS was sent. Use the demo code below.",
            demo_code=otp,
        )
    return PhoneVerificationRequestResponse(
        status=sms_result.status,
        message=sms_result.error or "The verification code could not be sent.",
    )


@router.post("/me/phone/verify", response_model=UserResponse)
async def verify_phone(
    verification_in: PhoneVerificationVerify,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(PhoneVerificationCode)
        .where(
            PhoneVerificationCode.user_id == user.id,
            PhoneVerificationCode.used.is_(False),
        )
        .order_by(PhoneVerificationCode.created_at.desc())
    )
    verification = result.scalars().first()
    now = datetime.now(timezone.utc)
    expires_at = (
        verification.expires_at.replace(tzinfo=timezone.utc)
        if verification is not None and verification.expires_at.tzinfo is None
        else verification.expires_at if verification is not None else None
    )
    if verification is None or expires_at < now:
        raise HTTPException(status_code=400, detail="The phone code is invalid or expired.")
    if verification.attempts >= settings.PHONE_VERIFICATION_MAX_ATTEMPTS:
        verification.used = True
        await db.commit()
        raise HTTPException(status_code=400, detail="Too many incorrect attempts. Request a new code.")
    if not secrets.compare_digest(
        verification.code_hash, _hash_phone_code(verification_in.otp)
    ):
        verification.attempts += 1
        await db.commit()
        raise HTTPException(status_code=400, detail="The phone code is invalid or expired.")

    verification.used = True
    user.phone = verification.phone
    user.phone_verified = True
    await db.commit()
    await db.refresh(user)
    return user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_current_account(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await delete_user_account(db, user)
