"""End-to-end tests for the triage flow."""

import pytest
from httpx import AsyncClient


async def _register_and_login(client: AsyncClient, email: str) -> str:
    payload = {
        "email": email,
        "password": "Str0ng!Pass",
        "full_name": "Triage Patient",
        "role": "patient",
    }
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 201, r.text
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": payload["password"]},
    )
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_full_triage_flow_high_risk(client: AsyncClient) -> None:
    token = await _register_and_login(client, "triage1@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.post(
        "/api/v1/triage/sessions", json={"language": "ru"}, headers=headers
    )
    assert r.status_code == 201, r.text
    body = r.json()
    session_id = body["session_id"]
    assert body["status"] == "in_progress"
    assert body["next_question"]["id"] == "Q1_main_complaint"

    answers = {
        "Q1_main_complaint": {"value": "Сильная боль в груди и одышка"},
        "Q2_pain_scale": {"value": 9},
        "Q3_duration": {"value": "1-3 дня"},
        "Q4_fever": {"value": False},
        "Q5_red_flags": {"value": True},
        "Q6_meds": {"value": "нет"},
        "Q7_allergies": {"value": "нет"},
    }
    current_qid = body["next_question"]["id"]
    while current_qid:
        r = await client.post(
            f"/api/v1/triage/sessions/{session_id}/answers",
            json={"question_id": current_qid, "answer": answers[current_qid]},
            headers=headers,
        )
        assert r.status_code == 200, r.text
        next_q = r.json()["next_question"]
        current_qid = next_q["id"] if next_q else None

    r = await client.post(
        f"/api/v1/triage/sessions/{session_id}/complete", headers=headers
    )
    assert r.status_code == 200, r.text
    result = r.json()["result"]
    assert result["risk_level"] == "high"
    assert result["ai_summary"]
    assert result["ai_model"]


@pytest.mark.asyncio
async def test_triage_answer_out_of_order_conflicts(client: AsyncClient) -> None:
    token = await _register_and_login(client, "triage2@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.post(
        "/api/v1/triage/sessions", json={"language": "ru"}, headers=headers
    )
    session_id = r.json()["session_id"]

    r = await client.post(
        f"/api/v1/triage/sessions/{session_id}/answers",
        json={"question_id": "Q3_duration", "answer": {"value": "1-3 дня"}},
        headers=headers,
    )
    assert r.status_code == 409
