"""Triage repository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.triage import TriageSession
from app.repositories.base import BaseRepository


class TriageRepository(BaseRepository[TriageSession]):
    model = TriageSession

    async def get_with_relations(self, session_id: UUID) -> TriageSession | None:
        stmt = (
            select(TriageSession)
            .where(TriageSession.id == session_id, TriageSession.deleted_at.is_(None))
            .options(selectinload(TriageSession.answers), selectinload(TriageSession.result))
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_for_patient(
        self, patient_id: UUID, *, page: int, page_size: int
    ) -> tuple[list[TriageSession], int]:
        return await self.list_paginated(
            page=page,
            page_size=page_size,
            filters=[
                TriageSession.patient_id == patient_id,
                TriageSession.deleted_at.is_(None),
            ],
            order_by=TriageSession.created_at.desc(),
        )
