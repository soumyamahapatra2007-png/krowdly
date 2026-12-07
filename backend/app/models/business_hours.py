from datetime import time

from sqlalchemy import Boolean, ForeignKey, Integer, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class BusinessHours(Base):
    __tablename__ = "business_hours"
    __table_args__ = (
        UniqueConstraint(
            "business_id",
            "day_of_week",
            name="uq_business_hours_business_day",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id"), nullable=False
    )

    day_of_week: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    is_closed: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    opens_at: Mapped[time | None] = mapped_column(
        Time, nullable=True
    )

    closes_at: Mapped[time | None] = mapped_column(
        Time, nullable=True
    )

    business: Mapped["Business"] = relationship("Business")
