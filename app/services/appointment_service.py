"""Appointment service."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.appointment import Appointment, AppointmentStatus
from app.models.user import User, UserRole
from app.repositories.appointment_repo import AppointmentRepository
from app.repositories.doctor_repo import DoctorRepository
from app.repositories.patient_repo import PatientRepository
from app.schemas.appointment import AppointmentCreate


class AppointmentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.appointments = AppointmentRepository(session)
        self.patients = PatientRepository(session)
        self.doctors = DoctorRepository(session)

    async def create_for_patient(
        self, *, patient_user: User, data: AppointmentCreate
    ) -> Appointment:
        if patient_user.role != UserRole.PATIENT:
            raise ForbiddenError("Only patients can book appointments")
        profile = await self.patients.get_by_user_id(patient_user.id)
        if profile is None:
            raise NotFoundError("Patient profile not found")
        doctor = await self.doctors.get(data.doctor_id)
        if doctor is None or doctor.deleted_at is not None:
            raise NotFoundError("Doctor not found")
        if await self.appointments.has_conflict(
            doctor_id=doctor.id,
            scheduled_at=data.scheduled_at,
            duration_minutes=data.duration_minutes,
        ):
            raise ConflictError("Selected time slot is no longer available")

        appt = Appointment(
            patient_id=profile.id,
            doctor_id=doctor.id,
            clinic_id=patient_user.clinic_id,
            triage_session_id=data.triage_session_id,
            scheduled_at=data.scheduled_at,
            duration_minutes=data.duration_minutes,
            reason=data.reason,
        )
        await self.appointments.add(appt)
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def get_for_user(self, *, user: User, appointment_id: UUID) -> Appointment:
        appt = await self.appointments.get(appointment_id)
        if appt is None or appt.deleted_at is not None:
            raise NotFoundError("Appointment not found")
        await self._authorize(user, appt)
        return appt

    async def cancel(
        self, *, user: User, appointment_id: UUID, reason: str | None
    ) -> Appointment:
        appt = await self.get_for_user(user=user, appointment_id=appointment_id)
        if appt.status != AppointmentStatus.SCHEDULED:
            raise ConflictError("Only scheduled appointments can be cancelled")
        appt.status = AppointmentStatus.CANCELLED
        appt.cancel_reason = reason
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def complete(self, *, user: User, appointment_id: UUID) -> Appointment:
        appt = await self.get_for_user(user=user, appointment_id=appointment_id)
        if user.role != UserRole.DOCTOR:
            raise ForbiddenError("Only the assigned doctor can complete an appointment")
        doctor_profile = await self.doctors.get_by_user_id(user.id)
        if doctor_profile is None or doctor_profile.id != appt.doctor_id:
            raise ForbiddenError("Doctor mismatch")
        if appt.status != AppointmentStatus.SCHEDULED:
            raise ConflictError("Only scheduled appointments can be completed")
        appt.status = AppointmentStatus.COMPLETED
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def list_for_user(
        self,
        *,
        user: User,
        status: AppointmentStatus | None,
        date_from: datetime | None,
        date_to: datetime | None,
        page: int,
        page_size: int,
    ) -> tuple[list[Appointment], int]:
        if user.role == UserRole.PATIENT:
            profile = await self.patients.get_by_user_id(user.id)
            if profile is None:
                return [], 0
            return await self.appointments.list_for_user(
                patient_id=profile.id,
                status=status,
                date_from=date_from,
                date_to=date_to,
                page=page,
                page_size=page_size,
            )
        if user.role == UserRole.DOCTOR:
            profile = await self.doctors.get_by_user_id(user.id)
            if profile is None:
                return [], 0
            return await self.appointments.list_for_user(
                doctor_id=profile.id,
                status=status,
                date_from=date_from,
                date_to=date_to,
                page=page,
                page_size=page_size,
            )
        # admin: clinic-wide listing — handled by AdminService for clarity.
        return await self.appointments.list_for_user(
            status=status,
            date_from=date_from,
            date_to=date_to,
            page=page,
            page_size=page_size,
        )

    async def _authorize(self, user: User, appt: Appointment) -> None:
        if user.role == UserRole.ADMIN:
            return
        if user.role == UserRole.PATIENT:
            profile = await self.patients.get_by_user_id(user.id)
            if profile and profile.id == appt.patient_id:
                return
        if user.role == UserRole.DOCTOR:
            profile = await self.doctors.get_by_user_id(user.id)
            if profile and profile.id == appt.doctor_id:
                return
        raise ForbiddenError("You don't have access to this appointment")
