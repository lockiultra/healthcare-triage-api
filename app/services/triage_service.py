"""Triage state machine + AI orchestration."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.triage import (
    RiskLevel,
    TriageAnswer,
    TriageResult,
    TriageSession,
    TriageStatus,
)
from app.models.user import User, UserRole
from app.repositories.patient_repo import PatientRepository
from app.repositories.triage_repo import TriageRepository
from app.schemas.triage import (
    QuestionType,
    TriageAnswerRequest,
    TriageProgress,
)
from app.services.ai.client import TriageAIClient, get_ai_client
from app.services.ai.prompts import (
    QUESTION_BY_ID,
    QUESTIONNAIRE_VERSION,
    QUESTIONS,
    next_question,
)


class TriageService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        ai_client: TriageAIClient | None = None,
    ) -> None:
        self.session = session
        self.repo = TriageRepository(session)
        self.patients = PatientRepository(session)
        self.ai = ai_client or get_ai_client()

    async def start(self, *, user: User, language: str) -> tuple[TriageSession, QuestionType]:
        if user.role != UserRole.PATIENT:
            raise ForbiddenError("Only patients can start triage")
        profile = await self.patients.get_by_user_id(user.id)
        if profile is None:
            raise NotFoundError("Patient profile not found")
        first = QUESTIONS[0]
        session = TriageSession(
            patient_id=profile.id,
            status=TriageStatus.IN_PROGRESS,
            started_at=datetime.now(UTC),
            current_question_id=first.id,
            meta={"language": language, "questionnaire_version": QUESTIONNAIRE_VERSION},
        )
        await self.repo.add(session)
        await self.session.commit()
        await self.session.refresh(session)
        return session, first

    async def submit_answer(
        self, *, user: User, session_id: UUID, data: TriageAnswerRequest
    ) -> tuple[QuestionType | None, TriageProgress, bool]:
        session = await self._get_owned_session(user, session_id)
        if session.status != TriageStatus.IN_PROGRESS:
            raise ConflictError("Session is not in progress")
        question = QUESTION_BY_ID.get(data.question_id)
        if question is None:
            raise NotFoundError("Unknown question_id")
        if session.current_question_id != data.question_id:
            raise ConflictError(
                f"Expected answer for question {session.current_question_id}, "
                f"got {data.question_id}"
            )

        answer = TriageAnswer(
            session_id=session.id,
            question_id=question.id,
            question_text=question.text,
            answer=data.answer,
            answered_at=datetime.now(UTC),
        )
        self.session.add(answer)

        nxt = next_question(question.id)
        session.current_question_id = nxt.id if nxt else None
        await self.session.commit()
        await self.session.refresh(session)

        progress = TriageProgress(
            answered=len(session.answers),
            total_estimate=len(QUESTIONS),
        )
        return nxt, progress, nxt is None

    async def complete(self, *, user: User, session_id: UUID) -> TriageSession:
        session = await self._get_owned_session(user, session_id)
        if session.status == TriageStatus.COMPLETED:
            return session
        answers_payload = [
            {
                "question_id": a.question_id,
                "question_text": a.question_text,
                "answer": a.answer,
            }
            for a in session.answers
        ]
        language = (session.meta or {}).get("language", "ru")
        ai_summary = await self.ai.summarize(language=language, answers=answers_payload)

        result = TriageResult(
            session_id=session.id,
            structured_symptoms=ai_summary.structured_symptoms,
            duration=ai_summary.duration,
            risk_level=ai_summary.risk_level,
            ai_summary=ai_summary.summary,
            ai_model=ai_summary.model,
            ai_prompt_version=ai_summary.prompt_version,
            confidence=ai_summary.confidence,
        )
        self.session.add(result)
        session.status = TriageStatus.COMPLETED
        session.completed_at = datetime.now(UTC)
        session.current_question_id = None
        await self.session.commit()
        # Expire the cached relation so it is reloaded with the new result.
        self.session.expire(session, ["result"])
        await self.session.refresh(session, attribute_names=["result"])
        return session

    async def get_session(self, *, user: User, session_id: UUID) -> TriageSession:
        return await self._get_owned_session(user, session_id)

    async def list_history_for_patient(
        self,
        *,
        requesting_user: User,
        patient_id: UUID,
        page: int,
        page_size: int,
    ) -> tuple[list[TriageSession], int]:
        if requesting_user.role == UserRole.PATIENT:
            profile = await self.patients.get_by_user_id(requesting_user.id)
            if profile is None or profile.id != patient_id:
                raise ForbiddenError("Patients can only view their own history")
        elif requesting_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
            raise ForbiddenError("Insufficient permissions")
        return await self.repo.list_for_patient(patient_id, page=page, page_size=page_size)

    async def _get_owned_session(self, user: User, session_id: UUID) -> TriageSession:
        session = await self.repo.get_with_relations(session_id)
        if session is None:
            raise NotFoundError("Triage session not found")
        if user.role == UserRole.PATIENT:
            profile = await self.patients.get_by_user_id(user.id)
            if profile is None or profile.id != session.patient_id:
                raise ForbiddenError("Not your triage session")
        elif user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
            raise ForbiddenError("Insufficient permissions")
        return session

    @staticmethod
    def risk_level_default() -> RiskLevel:
        return RiskLevel.LOW
