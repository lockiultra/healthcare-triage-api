"""Doctor profile."""

from uuid import UUID

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPKMixin


class DoctorProfile(UUIDPKMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "doctor_profiles"

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    specialization: Mapped[str] = mapped_column(String(128), nullable=False)
    license_number: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    years_of_experience: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    user: Mapped["User"] = relationship(back_populates="doctor_profile", lazy="selectin")  # noqa: F821
    availability: Mapped[list["DoctorAvailability"]] = relationship(  # noqa: F821
        back_populates="doctor", cascade="all, delete-orphan", lazy="selectin"
    )
