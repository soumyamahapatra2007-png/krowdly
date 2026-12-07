
from sqlalchemy import Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Service(Base):
    __tablename__ = "services"
    __table_args__ = (
        Index("ix_services_business_id", "business_id"),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id"), nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    price: Mapped[float] = mapped_column(
        Float, nullable=False
    )

    duration_minutes: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    business: Mapped["Business"] = relationship("Business")
