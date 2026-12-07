
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class Business(Base):
    __tablename__ = "businesses"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    category: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    address: Mapped[str] = mapped_column(
        String(300), nullable=False
    )

    capacity: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    latitude: Mapped[float | None] = mapped_column(
        Float, nullable=True, index=True
    )

    longitude: Mapped[float | None] = mapped_column(
        Float, nullable=True, index=True
    )

    phone: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    owner: Mapped["User"] = relationship(
        "User", back_populates="businesses"
    )
