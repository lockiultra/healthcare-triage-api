"""Doctor repository."""

from uuid import UUID

from sqlalchemy import select

from app.models.doctor_availability import DoctorAvailability
from app.models.doctor_profile import DoctorProfile
from app.repositories.base import BaseRepository


class DoctorRepository(BaseRepository[DoctorProfile]):
    model = DoctorProfile

    async def get_by_user_id(self, user_id: UUID) -> DoctorProfile | None:
        stmt = select(DoctorProfile).where(
            DoctorProfile.user_id == user_id,
            DoctorProfile.deleted_at.is_(None),
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_availability(self, doctor_id: UUID) -> list[DoctorAvailability]:
        stmt = (
            select(DoctorAvailability)
            .where(DoctorAvailability.doctor_id == doctor_id)
            .order_by(DoctorAvailability.weekday, DoctorAvailability.start_time)
        )
        return list((await self.session.execute(stmt)).scalars().all())
