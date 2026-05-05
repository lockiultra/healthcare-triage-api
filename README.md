# Healthcare Triage API

Production-ready MVP backend for an AI-driven healthcare triage system.

- **Patients** complete a structured AI triage (symptom questionnaire).
- **Doctors** receive structured summaries before appointments.
- **Clinic admins** manage doctors, schedules and patients.

## Tech stack

- Python 3.11 + FastAPI
- PostgreSQL 16 with SQLAlchemy 2.x async
- Alembic for migrations
- Pydantic v2 schemas + `pydantic-settings`
- JWT auth (access + refresh) with `passlib[bcrypt]`
- Pluggable AI client (mock by default, OpenAI optional)
- Structured logging via `structlog`
- pytest + httpx for tests

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

The API will be available at http://localhost:8000 (OpenAPI: `/docs`).
On first start the container runs `alembic upgrade head`.

## Local development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .[dev]
cp .env.example .env

# start postgres separately, then:
alembic upgrade head
uvicorn app.main:app --reload
```

## Project layout

```
app/
├── core/           # config, security (JWT, hashing), middleware, deps, exceptions
├── db/             # SQLAlchemy engine, session, base + mixins
├── models/         # ORM models (User, Clinic, PatientProfile, DoctorProfile, ...)
├── schemas/        # Pydantic request/response models
├── repositories/   # CRUD + queries (no business logic)
├── services/       # business logic (auth, triage state machine, AI)
│   └── ai/         # TriageAIClient protocol + Mock/OpenAI implementations
├── routers/        # HTTP layer (auth, users, doctors, appointments, triage, ...)
├── utils/
└── main.py         # FastAPI app factory

alembic/            # migrations
tests/
├── unit/           # fast, no DB
└── integration/    # full HTTP flow against PostgreSQL
```

## Authentication

- `POST /api/v1/auth/register` — patient self-registration.
- `POST /api/v1/auth/login` — returns `access_token` (15 min) and `refresh_token` (7 days).
- `POST /api/v1/auth/refresh` — rotate access token.

Send `Authorization: Bearer <access_token>` with all protected requests.

## Triage flow

```
POST /triage/sessions                          # start
POST /triage/sessions/{id}/answers             # step-by-step
POST /triage/sessions/{id}/complete            # → AI summary, risk_level, structured symptoms
GET  /triage/sessions/{id}/result              # idempotent fetch
GET  /patients/{patient_id}/triage-history     # for doctor / patient self
```

The default AI provider is a deterministic mock (rule-based summarizer)
so the service runs end-to-end without external API keys. Set
`AI_PROVIDER=openai` and `OPENAI_API_KEY=...` to switch to the OpenAI
backend.

## Roles & access control

| Endpoint group | Patient | Doctor | Admin |
|---|---|---|---|
| `/auth/*` | ✓ | ✓ | ✓ |
| `/users/me` | ✓ | ✓ | ✓ |
| `/doctors` (list/get) | ✓ | ✓ | ✓ |
| `POST /doctors` | — | — | ✓ |
| `PUT /doctors/{id}/availability` | — | self | ✓ |
| `POST /appointments` | ✓ | — | — |
| `PATCH /appointments/{id}/cancel` | self | — | ✓ |
| `PATCH /appointments/{id}/complete` | — | self | — |
| `/triage/*` | self | view | view |
| `/admin/*` | — | — | ✓ |

## Testing

```bash
# unit tests run anywhere
pytest tests/unit

# full suite (requires PostgreSQL)
pytest
```

Integration tests automatically skip when PostgreSQL is unreachable.

## Production checklist (next steps)

- Replace mock AI with a hardened LLM client (JSON-schema-validated responses, retries, fallback).
- Add Redis-backed refresh-token blacklist + rate limiting on `/auth/*`.
- Encrypt PII columns (e.g. `medical_record_number`) with `pgcrypto`.
- Wire Sentry + OpenTelemetry exporters.
- Move AI summary generation to a background worker (Celery/ARQ).
- Add HIPAA / GDPR access logging for any read of PHI.
