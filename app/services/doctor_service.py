"""Doctor service."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.doctor_availability import DoctorAvailability
from app.models.doctor_profile import DoctorProfile
from app.models.user import User, UserRole
from app.repositories.doctor_repo import DoctorRepository
from app.repositories.user_repo import UserRepository
from app.schemas.doctor import AvailabilityUpdate, DoctorCreate


class DoctorService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.doctors = DoctorRepository(session)
        self.users = UserRepository(session)

    async def create(self, data: DoctorCreate, *, clinic_id: UUID | None = None) -> DoctorProfile:
        if await self.users.get_by_email(data.email) is not None:
            raise ConflictError("User with this email already exists")
        user = User(
            email=data.email,
            password_hash=hash_password(data.password),
            full_name=data.full_name,
            role=UserRole.DOCTOR,
            clinic_id=clinic_id,
            is_verified=True,
        )
        await self.users.add(user)
        profile = DoctorProfile(
            user_id=user.id,
            specialization=data.specialization,
            license_number=data.license_number,
            bio=data.bio,
            years_of_experience=data.years_of_experience,
        )
        await self.doctors.add(profile)
        await self.session.commit()
        await self.session.refresh(profile)
        return profile

    async def get(self, doctor_id: UUID) -> DoctorProfile:
        doctor = await self.doctors.get(doctor_id)
        if doctor is None or doctor.deleted_at is not None:
            raise NotFoundError("Doctor not found")
        return doctor

    async def replace_availability(
        self, doctor_id: UUID, data: AvailabilityUpdate
    ) -> list[DoctorAvailability]:
        doctor = await self.get(doctor_id)
        # Replace all existing slots — simplest semantics for MVP.
        for slot in list(doctor.availability):
            await self.session.delete(slot)
        await self.session.flush()
        new_slots = [
            DoctorAvailability(
                doctor_id=doctor.id,
                weekday=s.weekday,
                start_time=s.start_time,
                end_time=s.end_time,
                slot_duration_minutes=s.slot_duration_minutes,
            )
            for s in data.slots
        ]
        self.session.add_all(new_slots)
        await self.session.commit()
        return await self.doctors.list_availability(doctor.id)

    async def list_availability(self, doctor_id: UUID) -> list[DoctorAvailability]:
        await self.get(doctor_id)  # ensure exists
        return await self.doctors.list_availability(doctor_id)
