"""Test configuration — sets safe environment defaults."""

import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET", "test-secret-do-not-use-in-prod")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://triage:triage@localhost:5432/triage_test")
os.environ.setdefault("AI_PROVIDER", "mock")
