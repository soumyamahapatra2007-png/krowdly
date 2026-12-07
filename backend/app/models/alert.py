
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_business_created_at", "business_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id"), nullable=False
    )

    alert_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    message: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), default="unread", nullable=False
    )

    camera_id: Mapped[int | None] = mapped_column(
        ForeignKey("cameras.id"), nullable=True, index=True
    )

    event_key: Mapped[str | None] = mapped_column(
        String(120), nullable=True, index=True
    )

    detected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    notification_status: Mapped[str] = mapped_column(
        String(30), default="not_sent", nullable=False
    )

    notification_provider_message_id: Mapped[str | None] = mapped_column(
        String(120), nullable=True
    )

    notification_error: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    business: Mapped["Business"] = relationship("Business")

