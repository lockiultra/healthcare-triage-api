"""Deterministic mock AI client for local development and tests."""

from typing import Any

from app.models.triage import RiskLevel
from app.services.ai.client import AISummary

_HIGH_RISK_TOKENS = (
    "chest pain",
    "боль в груди",
    "shortness of breath",
    "одышк",
    "fainting",
    "обморок",
    "loss of consciousness",
    "потеря сознан",
    "stroke",
    "инсульт",
    "severe bleeding",
    "сильное кровотечен",
)
_MEDIUM_RISK_TOKENS = (
    "fever",
    "температура",
    "vomiting",
    "рвот",
    "headache",
    "головная бол",
    "migraine",
    "мигрен",
    "abdominal pain",
    "боль в живот",
)


def _flatten(answers: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for a in answers:
        ans = a.get("answer") or {}
        if isinstance(ans, dict):
            for v in ans.values():
                if v is not None:
                    parts.append(str(v))
        else:
            parts.append(str(ans))
        if a.get("question_text"):
            parts.append(str(a["question_text"]))
    return " ".join(parts).lower()


def _classify(text: str) -> RiskLevel:
    if any(tok in text for tok in _HIGH_RISK_TOKENS):
        return RiskLevel.HIGH
    if any(tok in text for tok in _MEDIUM_RISK_TOKENS):
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


def _extract_duration(text: str) -> str | None:
    import re

    m = re.search(
        r"(\d+)\s*(день|дня|дней|day|days|hour|hours|час|часа|часов|week|weeks|неделя|недели|недель)",
        text,
    )
    return m.group(0) if m else None


def _extract_symptoms(text: str) -> list[dict[str, Any]]:
    symptoms: list[dict[str, Any]] = []
    catalog = {
        "headache": ("headache", "головная бол"),
        "fever": ("fever", "температура"),
        "cough": ("cough", "кашел"),
        "chest_pain": ("chest pain", "боль в груди"),
        "shortness_of_breath": ("shortness of breath", "одышк"),
        "abdominal_pain": ("abdominal pain", "боль в живот"),
        "nausea": ("nausea", "тошнот"),
    }
    for key, tokens in catalog.items():
        if any(t in text for t in tokens):
            symptoms.append({"name": key, "severity": None})
    return symptoms


class MockTriageAI:
    """Rule-based triage summarizer."""

    model_name = "mock-triage-v1"
    prompt_version = "v1"

    async def summarize(
        self, *, language: str, answers: list[dict[str, Any]]
    ) -> AISummary:
        text = _flatten(answers)
        risk = _classify(text)
        duration = _extract_duration(text)
        symptoms = _extract_symptoms(text)

        if language.startswith("ru"):
            risk_phrase = {
                RiskLevel.LOW: "низкий",
                RiskLevel.MEDIUM: "средний",
                RiskLevel.HIGH: "высокий",
            }[risk]
            symptom_names = ", ".join(s["name"] for s in symptoms) or "без выраженных жалоб"
            summary = (
                f"Пациент сообщает о следующих симптомах: {symptom_names}. "
                f"Продолжительность: {duration or 'не указана'}. "
                f"Оценочный уровень риска — {risk_phrase}. "
                "Рекомендуется консультация профильного специалиста."
            )
        else:
            symptom_names = ", ".join(s["name"] for s in symptoms) or "no notable symptoms"
            summary = (
                f"Patient reports the following symptoms: {symptom_names}. "
                f"Duration: {duration or 'not specified'}. "
                f"Estimated risk level: {risk.value}. "
                "Specialist consultation is recommended."
            )

        return AISummary(
            structured_symptoms=symptoms,
            duration=duration,
            risk_level=risk,
            summary=summary,
            confidence=0.7,
            model=self.model_name,
            prompt_version=self.prompt_version,
        )
