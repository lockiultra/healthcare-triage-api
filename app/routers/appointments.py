"""Appointment router."""

from datetime import datetime
from math import ceil
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.appointment import AppointmentStatus
from app.models.user import User
from app.schemas.appointment import AppointmentCancel, AppointmentCreate, AppointmentRead
from app.schemas.common import Page
from app.services.appointment_service import AppointmentService

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.post("", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    payload: AppointmentCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> AppointmentRead:
    service = AppointmentService(session)
    appt = await service.create_for_patient(patient_user=user, data=payload)
    return AppointmentRead.model_validate(appt)


@router.get("", response_model=Page[AppointmentRead])
async def list_appointments(
    status_filter: AppointmentStatus | None = Query(default=None, alias="status"),
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> Page[AppointmentRead]:
    service = AppointmentService(session)
    items, total = await service.list_for_user(
        user=user,
        status=status_filter,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    return Page[AppointmentRead](
        items=[AppointmentRead.model_validate(a) for a in items],
        page=page,
        page_size=page_size,
        total=total,
        pages=ceil(total / page_size) if total else 0,
    )


@router.get("/{appointment_id}", response_model=AppointmentRead)
async def get_appointment(
    appointment_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> AppointmentRead:
    service = AppointmentService(session)
    appt = await service.get_for_user(user=user, appointment_id=appointment_id)
    return AppointmentRead.model_validate(appt)


@router.patch("/{appointment_id}/cancel", response_model=AppointmentRead)
async def cancel_appointment(
    appointment_id: UUID,
    payload: AppointmentCancel,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> AppointmentRead:
    service = AppointmentService(session)
    appt = await service.cancel(
        user=user, appointment_id=appointment_id, reason=payload.cancel_reason
    )
    return AppointmentRead.model_validate(appt)


@router.patch("/{appointment_id}/complete", response_model=AppointmentRead)
async def complete_appointment(
    appointment_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> AppointmentRead:
    service = AppointmentService(session)
    appt = await service.complete(user=user, appointment_id=appointment_id)
    return AppointmentRead.model_validate(appt)
