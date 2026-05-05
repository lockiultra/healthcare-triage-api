"""Unit tests for the mock triage AI summarizer."""

import pytest

from app.models.triage import RiskLevel
from app.services.ai.mock_client import MockTriageAI


@pytest.mark.asyncio
async def test_mock_ai_high_risk_chest_pain() -> None:
    ai = MockTriageAI()
    summary = await ai.summarize(
        language="ru",
        answers=[
            {
                "question_id": "Q1_main_complaint",
                "question_text": "Жалоба",
                "answer": {"value": "Сильная боль в груди и одышка"},
            },
        ],
    )
    assert summary.risk_level == RiskLevel.HIGH
    assert summary.summary
    assert summary.model == "mock-triage-v1"


@pytest.mark.asyncio
async def test_mock_ai_medium_risk_headache() -> None:
    ai = MockTriageAI()
    summary = await ai.summarize(
        language="ru",
        answers=[
            {
                "question_id": "Q1_main_complaint",
                "question_text": "Жалоба",
                "answer": {"value": "Головная боль уже 3 дня"},
            },
        ],
    )
    assert summary.risk_level == RiskLevel.MEDIUM
    assert any(s["name"] == "headache" for s in summary.structured_symptoms)
    assert summary.duration is not None


@pytest.mark.asyncio
async def test_mock_ai_low_risk_default() -> None:
    ai = MockTriageAI()
    summary = await ai.summarize(
        language="en",
        answers=[
            {"question_id": "Q1", "question_text": "complaint", "answer": {"value": "tired"}},
        ],
    )
    assert summary.risk_level == RiskLevel.LOW
