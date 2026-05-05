"""Triage router."""

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models.user import User
from app.schemas.triage import (
    TriageAnswerRequest,
    TriageAnswerResponse,
    TriageCompleteResponse,
    TriageProgress,
    TriageResultRead,
    TriageSessionRead,
    TriageStartRequest,
    TriageStartResponse,
)
from app.services.ai.prompts import QUESTIONS
from app.services.triage_service import TriageService

router = APIRouter(prefix="/triage", tags=["triage"])


@router.post(
    "/sessions",
    response_model=TriageStartResponse,
    status_code=status.HTTP_201_CREATED,
)
async def start_session(
    payload: TriageStartRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> TriageStartResponse:
    service = TriageService(session)
    triage_session, first_question = await service.start(user=user, language=payload.language)
    return TriageStartResponse(
        session_id=triage_session.id,
        status=triage_session.status,
        next_question=first_question,
        progress=TriageProgress(answered=0, total_estimate=len(QUESTIONS)),
    )


@router.get("/sessions/{session_id}", response_model=TriageSessionRead)
async def get_session(
    session_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> TriageSessionRead:
    service = TriageService(session)
    triage_session = await service.get_session(user=user, session_id=session_id)
    return TriageSessionRead.model_validate(triage_session)


@router.post(
    "/sessions/{session_id}/answers",
    response_model=TriageAnswerResponse,
)
async def submit_answer(
    session_id: UUID,
    payload: TriageAnswerRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> TriageAnswerResponse:
    service = TriageService(session)
    nxt, progress, complete = await service.submit_answer(
        user=user, session_id=session_id, data=payload
    )
    return TriageAnswerResponse(next_question=nxt, progress=progress, is_complete=complete)


@router.post(
    "/sessions/{session_id}/complete",
    response_model=TriageCompleteResponse,
)
async def complete_session(
    session_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> TriageCompleteResponse:
    service = TriageService(session)
    triage_session = await service.complete(user=user, session_id=session_id)
    if triage_session.result is None:
        raise NotFoundError("Triage result not generated")
    return TriageCompleteResponse(
        session_id=triage_session.id,
        status=triage_session.status,
        result=TriageResultRead.model_validate(triage_session.result),
    )


@router.get(
    "/sessions/{session_id}/result",
    response_model=TriageResultRead,
)
async def get_result(
    session_id: UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> TriageResultRead:
    service = TriageService(session)
    triage_session = await service.get_session(user=user, session_id=session_id)
    if triage_session.result is None:
        raise NotFoundError("Triage result not available")
    return TriageResultRead.model_validate(triage_session.result)
