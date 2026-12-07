
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class OccupancyRecord(Base):
    __tablename__ = "occupancy_records"
    __table_args__ = (
        Index(
            "ix_occupancy_business_recorded_at",
            "business_id",
            "recorded_at",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id"), nullable=False
    )

    camera_id: Mapped[int | None] = mapped_column(
        ForeignKey("cameras.id"), nullable=True, index=True
    )

    people_count: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    capacity: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    crowd_level: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    estimated_wait_minutes: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    confidence_score: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False
    )

    camera_health: Mapped[str] = mapped_column(
        String(30), default="unknown", nullable=False
    )

    source: Mapped[str] = mapped_column(
        String(30), default="manual", nullable=False
    )

    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    business: Mapped["Business"] = relationship("Business")
