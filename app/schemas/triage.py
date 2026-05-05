"""Triage schemas."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.triage import RiskLevel, TriageStatus


class TriageStartRequest(BaseModel):
    language: str = Field(default="ru", max_length=8)


class QuestionType(BaseModel):
    id: str
    text: str
    type: Literal["text", "choice", "scale", "boolean"]
    required: bool = True
    options: list[str] | None = None
    min: int | None = None
    max: int | None = None


class TriageProgress(BaseModel):
    answered: int
    total_estimate: int


class TriageStartResponse(BaseModel):
    session_id: UUID
    status: TriageStatus
    next_question: QuestionType | None
    progress: TriageProgress


class TriageAnswerRequest(BaseModel):
    question_id: str = Field(min_length=1, max_length=64)
    answer: dict[str, Any]


class TriageAnswerResponse(BaseModel):
    next_question: QuestionType | None
    progress: TriageProgress
    is_complete: bool


class TriageSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: TriageStatus
    started_at: datetime | None
    completed_at: datetime | None
    current_question_id: str | None


class TriageResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: UUID
    risk_level: RiskLevel
    duration: str | None
    structured_symptoms: list[dict[str, Any]]
    ai_summary: str
    ai_model: str | None
    confidence: float | None
    created_at: datetime


class TriageCompleteResponse(BaseModel):
    session_id: UUID
    status: TriageStatus
    result: TriageResultRead
