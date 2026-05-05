"""Appointment repository."""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import and_, or_, select

from app.models.appointment import Appointment, AppointmentStatus
from app.repositories.base import BaseRepository


class AppointmentRepository(BaseRepository[Appointment]):
    model = Appointment

    async def has_conflict(
        self,
        *,
        doctor_id: UUID,
        scheduled_at: datetime,
        duration_minutes: int,
        exclude_id: UUID | None = None,
    ) -> bool:
        end_at = scheduled_at + timedelta(minutes=duration_minutes)
        # New appointment overlaps existing if existing.start < end and
        # existing.start + existing.duration > start. We approximate by
        # selecting candidates within a reasonable window then filtering.
        window_start = scheduled_at - timedelta(hours=12)
        window_end = end_at + timedelta(hours=12)
        stmt = select(Appointment).where(
            Appointment.doctor_id == doctor_id,
            Appointment.status == AppointmentStatus.SCHEDULED,
            Appointment.scheduled_at >= window_start,
            Appointment.scheduled_at <= window_end,
        )
        if exclude_id is not None:
            stmt = stmt.where(Appointment.id != exclude_id)
        candidates = (await self.session.execute(stmt)).scalars().all()
        for appt in candidates:
            appt_end = appt.scheduled_at + timedelta(minutes=appt.duration_minutes)
            if appt.scheduled_at < end_at and appt_end > scheduled_at:
                return True
        return False

    async def list_for_user(
        self,
        *,
        patient_id: UUID | None = None,
        doctor_id: UUID | None = None,
        status: AppointmentStatus | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Appointment], int]:
        filters = []
        if patient_id is not None and doctor_id is not None:
            filters.append(
                or_(
                    Appointment.patient_id == patient_id,
                    Appointment.doctor_id == doctor_id,
                )
            )
        elif patient_id is not None:
            filters.append(Appointment.patient_id == patient_id)
        elif doctor_id is not None:
            filters.append(Appointment.doctor_id == doctor_id)
        if status is not None:
            filters.append(Appointment.status == status)
        if date_from is not None:
            filters.append(Appointment.scheduled_at >= date_from)
        if date_to is not None:
            filters.append(Appointment.scheduled_at <= date_to)
        filters.append(Appointment.deleted_at.is_(None))
        return await self.list_paginated(
            page=page,
            page_size=page_size,
            filters=[and_(*filters)] if filters else None,
            order_by=Appointment.scheduled_at.desc(),
        )
