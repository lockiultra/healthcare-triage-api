"""Versioned triage questionnaire — kept in code for the MVP."""

from app.schemas.triage import QuestionType

QUESTIONNAIRE_VERSION = "v1"

QUESTIONS: list[QuestionType] = [
    QuestionType(
        id="Q1_main_complaint",
        text="Опишите вашу основную жалобу",
        type="text",
        required=True,
    ),
    QuestionType(
        id="Q2_pain_scale",
        text="Оцените интенсивность по шкале 1–10",
        type="scale",
        required=True,
        min=1,
        max=10,
    ),
    QuestionType(
        id="Q3_duration",
        text="Как долго длятся симптомы?",
        type="choice",
        required=True,
        options=[
            "менее 24 часов",
            "1-3 дня",
            "более 3 дней",
            "более недели",
        ],
    ),
    QuestionType(
        id="Q4_fever",
        text="Есть ли повышенная температура?",
        type="boolean",
        required=True,
    ),
    QuestionType(
        id="Q5_red_flags",
        text="Наблюдаются ли тревожные симптомы (боль в груди, одышка, потеря сознания)?",
        type="boolean",
        required=True,
    ),
    QuestionType(
        id="Q6_meds",
        text="Какие лекарства вы принимаете сейчас?",
        type="text",
        required=False,
    ),
    QuestionType(
        id="Q7_allergies",
        text="Есть ли у вас аллергии?",
        type="text",
        required=False,
    ),
]

QUESTION_BY_ID = {q.id: q for q in QUESTIONS}


def next_question(current_id: str | None) -> QuestionType | None:
    if current_id is None:
        return QUESTIONS[0]
    for i, q in enumerate(QUESTIONS):
        if q.id == current_id and i + 1 < len(QUESTIONS):
            return QUESTIONS[i + 1]
    return None
