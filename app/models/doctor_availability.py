"""Recurring weekly availability for a doctor."""

from datetime import time
from uuid import UUID

from sqlalchemy import ForeignKey, Integer, SmallInteger, Time, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin


class DoctorAvailability(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "doctor_availability"
    __table_args__ = (
        UniqueConstraint("doctor_id", "weekday", "start_time", name="uq_doctor_slot"),
    )

    doctor_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("doctor_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    weekday: Mapped[int] = mapped_column(SmallInteger, nullable=False)  # 0..6
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    slot_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)

    doctor: Mapped["DoctorProfile"] = relationship(back_populates="availability")  # noqa: F821
