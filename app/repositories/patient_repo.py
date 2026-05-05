"""Patient repository."""

from uuid import UUID

from sqlalchemy import select

from app.models.patient_profile import PatientProfile
from app.repositories.base import BaseRepository


class PatientRepository(BaseRepository[PatientProfile]):
    model = PatientProfile

    async def get_by_user_id(self, user_id: UUID) -> PatientProfile | None:
        stmt = select(PatientProfile).where(
            PatientProfile.user_id == user_id,
            PatientProfile.deleted_at.is_(None),
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()
