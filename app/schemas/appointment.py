"""Appointment schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.appointment import AppointmentStatus


class AppointmentCreate(BaseModel):
    doctor_id: UUID
    scheduled_at: datetime
    duration_minutes: int = Field(default=30, ge=5, le=240)
    reason: str | None = Field(default=None, max_length=255)
    triage_session_id: UUID | None = None


class AppointmentCancel(BaseModel):
    cancel_reason: str | None = Field(default=None, max_length=1000)


class AppointmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    doctor_id: UUID
    scheduled_at: datetime
    duration_minutes: int
    status: AppointmentStatus
    reason: str | None
    triage_session_id: UUID | None
    created_at: datetime
