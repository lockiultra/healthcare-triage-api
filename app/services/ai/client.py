"""AI client protocol + factory.

Triage AI is treated as a swappable component. The default ``MockTriageAI``
generates deterministic, rule-based summaries so the service is fully
runnable without external dependencies.
"""

from typing import Any, Protocol

from pydantic import BaseModel

from app.core.config import get_settings
from app.models.triage import RiskLevel


class AISummary(BaseModel):
    structured_symptoms: list[dict[str, Any]]
    duration: str | None
    risk_level: RiskLevel
    summary: str
    confidence: float
    model: str
    prompt_version: str


class TriageAIClient(Protocol):
    async def summarize(
        self, *, language: str, answers: list[dict[str, Any]]
    ) -> AISummary: ...


def get_ai_client() -> TriageAIClient:
    settings = get_settings()
    if settings.ai_provider == "openai" and settings.openai_api_key:
        from app.services.ai.openai_client import OpenAITriageAI

        return OpenAITriageAI()
    from app.services.ai.mock_client import MockTriageAI

    return MockTriageAI()
