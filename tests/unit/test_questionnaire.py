"""Unit tests for the triage questionnaire flow."""

from app.services.ai.prompts import QUESTIONS, next_question


def test_first_question_is_first_in_list() -> None:
    assert next_question(None) is QUESTIONS[0]


def test_next_question_advances_in_order() -> None:
    for i in range(len(QUESTIONS) - 1):
        nxt = next_question(QUESTIONS[i].id)
        assert nxt is not None
        assert nxt.id == QUESTIONS[i + 1].id


def test_no_question_after_last() -> None:
    assert next_question(QUESTIONS[-1].id) is None


def test_unknown_question_returns_none() -> None:
    assert next_question("does-not-exist") is None
