"""Patient profile."""

import enum
from datetime import date
from uuid import UUID

from sqlalchemy import Date, Enum, ForeignKey, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPKMixin


class Gender(str, enum.Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class PatientProfile(UUIDPKMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "patient_profiles"

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[Gender | None] = mapped_column(
        Enum(
            Gender,
            name="gender",
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=True,
    )
    medical_record_number: Mapped[str | None] = mapped_column(
        String(64), unique=True, nullable=True
    )
    allergies: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    chronic_conditions: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )

    user: Mapped["User"] = relationship(back_populates="patient_profile", lazy="selectin")  # noqa: F821
