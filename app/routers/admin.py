"""Admin (clinic-staff) router."""

from math import ceil
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import require_roles
from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models.appointment import Appointment, AppointmentStatus
from app.models.doctor_profile import DoctorProfile
from app.models.user import User, UserRole
from app.schemas.appointment import AppointmentRead
from app.schemas.common import Page
from app.schemas.doctor import DoctorRead

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/doctors",
    response_model=Page[DoctorRead],
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
async def list_clinic_doctors(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    session: AsyncSession = Depends(get_db),
) -> Page[DoctorRead]:
    stmt = (
        select(DoctorProfile)
        .join(User, User.id == DoctorProfile.user_id)
        .where(DoctorProfile.deleted_at.is_(None))
    )
    if actor.clinic_id:
        stmt = stmt.where(User.clinic_id == actor.clinic_id)
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    items = (await session.execute(stmt)).scalars().all()
    total = len(items)  # MVP: keep simple
    return Page[DoctorRead](
        items=[DoctorRead.model_validate(d) for d in items],
        page=page,
        page_size=page_size,
        total=total,
        pages=ceil(total / page_size) if total else 0,
    )


@router.get(
    "/appointments",
    response_model=Page[AppointmentRead],
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
async def list_clinic_appointments(
    status_filter: AppointmentStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    session: AsyncSession = Depends(get_db),
) -> Page[AppointmentRead]:
    stmt = select(Appointment).where(Appointment.deleted_at.is_(None))
    if actor.clinic_id:
        stmt = stmt.where(Appointment.clinic_id == actor.clinic_id)
    if status_filter is not None:
        stmt = stmt.where(Appointment.status == status_filter)
    stmt = stmt.order_by(Appointment.scheduled_at.desc())
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    rows = (await session.execute(stmt)).scalars().all()
    total = len(rows)
    return Page[AppointmentRead](
        items=[AppointmentRead.model_validate(a) for a in rows],
        page=page,
        page_size=page_size,
        total=total,
        pages=ceil(total / page_size) if total else 0,
    )


@router.post(
    "/users/{user_id}/deactivate",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
async def deactivate_user(
    user_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> None:
    user = await session.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found")
    user.is_active = False
    await session.commit()
