"""Medical summary router — for doctors and patients to view triage history."""

from math import ceil
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import Page
from app.schemas.triage import TriageResultRead, TriageSessionRead
from app.services.triage_service import TriageService

router = APIRouter(tags=["medical-summary"])


@router.get(
    "/patients/{patient_id}/triage-history",
    response_model=Page[TriageSessionRead],
)
async def patient_history(
    patient_id: UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> Page[TriageSessionRead]:
    service = TriageService(session)
    items, total = await service.list_history_for_patient(
        requesting_user=user,
        patient_id=patient_id,
        page=page,
        page_size=page_size,
    )
    return Page[TriageSessionRead](
        items=[TriageSessionRead.model_validate(s) for s in items],
        page=page,
        page_size=page_size,
        total=total,
        pages=ceil(total / page_size) if total else 0,
    )


@router.get(
    "/appointments/{appointment_id}/triage-summary",
    response_model=TriageResultRead,
)
async def appointment_summary(
    appointment_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> TriageResultRead:
    from app.services.appointment_service import AppointmentService

    appt_service = AppointmentService(session)
    appt = await appt_service.get_for_user(user=user, appointment_id=appointment_id)
    if appt.triage_session_id is None:
        raise NotFoundError("Appointment has no linked triage session")
    triage_service = TriageService(session)
    triage_session = await triage_service.get_session(
        user=user, session_id=appt.triage_session_id
    )
    if triage_session.result is None:
        raise NotFoundError("Triage result not available")
    return TriageResultRead.model_validate(triage_session.result)
