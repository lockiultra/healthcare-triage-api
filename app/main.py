"""FastAPI application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import install_middleware
from app.routers import (
    admin,
    appointments,
    auth,
    doctors,
    medical_summary,
    system,
    triage,
    users,
)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()

    app = FastAPI(
        title="Healthcare Triage API",
        version="0.1.0",
        description=(
            "Production-ready MVP backend for an AI-driven healthcare triage system. "
            "Patients complete a structured triage; doctors receive AI-generated summaries; "
            "clinic admins manage doctors and appointments."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_middleware(app)
    register_exception_handlers(app)

    api = settings.api_v1_prefix
    app.include_router(system.router)
    app.include_router(auth.router, prefix=api)
    app.include_router(users.router, prefix=api)
    app.include_router(doctors.router, prefix=api)
    app.include_router(appointments.router, prefix=api)
    app.include_router(triage.router, prefix=api)
    app.include_router(medical_summary.router, prefix=api)
    app.include_router(admin.router, prefix=api)

    return app


app = create_app()
