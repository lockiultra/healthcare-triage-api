"""Doctor router."""

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.doctor import (
    AvailabilityRead,
    AvailabilityUpdate,
    DoctorCreate,
    DoctorRead,
)
from app.services.doctor_service import DoctorService

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.post(
    "",
    response_model=DoctorRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
async def create_doctor(
    payload: DoctorCreate,
    actor: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DoctorRead:
    service = DoctorService(session)
    doctor = await service.create(payload, clinic_id=actor.clinic_id)
    return DoctorRead.model_validate(doctor)


@router.get("/{doctor_id}", response_model=DoctorRead)
async def get_doctor(
    doctor_id: UUID,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> DoctorRead:
    service = DoctorService(session)
    doctor = await service.get(doctor_id)
    return DoctorRead.model_validate(doctor)


@router.get("/{doctor_id}/availability", response_model=list[AvailabilityRead])
async def get_availability(
    doctor_id: UUID,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[AvailabilityRead]:
    service = DoctorService(session)
    slots = await service.list_availability(doctor_id)
    return [AvailabilityRead.model_validate(s) for s in slots]


@router.put(
    "/{doctor_id}/availability",
    response_model=list[AvailabilityRead],
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.DOCTOR))],
)
async def replace_availability(
    doctor_id: UUID,
    payload: AvailabilityUpdate,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[AvailabilityRead]:
    service = DoctorService(session)
    slots = await service.replace_availability(doctor_id, payload)
    return [AvailabilityRead.model_validate(s) for s in slots]
