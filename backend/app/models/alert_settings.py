from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class SecurityAlertSettings(Base):
    __tablename__ = "security_alert_settings"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id"), unique=True, nullable=False
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    after_hours_enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    occupancy_threshold_percent: Mapped[int] = mapped_column(
        Integer, default=90, nullable=False
    )

    grace_period_minutes: Mapped[int] = mapped_column(
        Integer, default=10, nullable=False
    )

    required_confirmed_frames: Mapped[int] = mapped_column(
        Integer, default=3, nullable=False
    )

    empty_frames_to_clear: Mapped[int] = mapped_column(
        Integer, default=3, nullable=False
    )

    sms_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=func.now(), nullable=True
    )

    business: Mapped["Business"] = relationship("Business")
