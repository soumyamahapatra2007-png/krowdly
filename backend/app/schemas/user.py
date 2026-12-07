
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: str = "customer"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: str
    is_active: bool
    phone: str | None = None
    phone_verified: bool = False
    created_at: datetime


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetVerify(BaseModel):
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")
    new_password: str = Field(min_length=8, max_length=72)


class PasswordResetRequestResponse(BaseModel):
    message: str


class PhoneVerificationRequest(BaseModel):
    phone: str = Field(
        min_length=7,
        max_length=30,
        pattern=r"^\+?[0-9][0-9 ()-]*[0-9]$",
    )


class PhoneVerificationRequestResponse(BaseModel):
    status: str
    message: str
    demo_code: str | None = None


class PhoneVerificationVerify(BaseModel):
    otp: str = Field(pattern=r"^\d{6}$")
