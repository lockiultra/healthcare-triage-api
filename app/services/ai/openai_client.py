"""OpenAI-backed triage summarizer.

The implementation deliberately keeps the dependency optional: it imports
``openai`` lazily so the project is runnable without the package installed.
"""

import json
from typing import Any

from app.core.config import get_settings
from app.models.triage import RiskLevel
from app.services.ai.client import AISummary
from app.services.ai.mock_client import MockTriageAI

PROMPT_VERSION = "v1"

SYSTEM_PROMPT = """You are a clinical triage assistant. Given a patient's
answers to a triage questionnaire, return a strict JSON object with keys:
  structured_symptoms: array of {name, severity, location?, onset?},
  duration: string or null,
  risk_level: one of "low" | "medium" | "high",
  summary: short clinical-style summary (max 120 words) in the requested language,
  confidence: float between 0 and 1.

Never recommend self-medication. If any red-flag symptoms are present
(chest pain, severe bleeding, loss of consciousness, stroke signs,
shortness of breath at rest), risk_level MUST be "high".
"""


class OpenAITriageAI:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._fallback = MockTriageAI()

    async def summarize(
        self, *, language: str, answers: list[dict[str, Any]]
    ) -> AISummary:
        try:
            from openai import AsyncOpenAI
        except ImportError:
            return await self._fallback.summarize(language=language, answers=answers)

        client = AsyncOpenAI(api_key=self._settings.openai_api_key)
        user_payload = {"language": language, "answers": answers}
        try:
            resp = await client.chat.completions.create(
                model=self._settings.openai_model,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
                ],
                temperature=0.2,
            )
            data = json.loads(resp.choices[0].message.content or "{}")
            return AISummary(
                structured_symptoms=data.get("structured_symptoms", []),
                duration=data.get("duration"),
                risk_level=RiskLevel(data.get("risk_level", "low")),
                summary=data.get("summary", ""),
                confidence=float(data.get("confidence", 0.5)),
                model=self._settings.openai_model,
                prompt_version=PROMPT_VERSION,
            )
        except Exception:
            return await self._fallback.summarize(language=language, answers=answers)
