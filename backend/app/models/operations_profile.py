from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class BusinessOperationsProfile(Base):
    __tablename__ = "business_operations_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    profile_type: Mapped[str] = mapped_column(String(20), nullable=False)

    employees_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    available_employees: Mapped[int | None] = mapped_column(Integer, nullable=True)
    service_stations: Mapped[int | None] = mapped_column(Integer, nullable=True)
    haircut_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    beard_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    other_service_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    seating_capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    table_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dining_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    average_table_turnover_per_hour: Mapped[float | None] = mapped_column(Float, nullable=True)

    service_capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    available_service_capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    default_service_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=func.now(), nullable=True
    )
