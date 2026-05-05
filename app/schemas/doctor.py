"""Doctor schemas."""

from datetime import time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class DoctorCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    specialization: str = Field(min_length=1, max_length=128)
    license_number: str | None = Field(default=None, max_length=64)
    bio: str | None = None
    years_of_experience: int = Field(default=0, ge=0, le=80)


class DoctorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    specialization: str
    license_number: str | None
    bio: str | None
    years_of_experience: int


class AvailabilitySlot(BaseModel):
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    slot_duration_minutes: int = Field(default=30, ge=5, le=240)

    @model_validator(mode="after")
    def _check_times(self) -> "AvailabilitySlot":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class AvailabilityUpdate(BaseModel):
    slots: list[AvailabilitySlot]


class AvailabilityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    weekday: int
    start_time: time
    end_time: time
    slot_duration_minutes: int
