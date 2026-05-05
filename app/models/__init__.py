"""SQLAlchemy ORM models — imported here so Alembic autogenerate sees them."""

from app.models.appointment import Appointment, AppointmentStatus
from app.models.audit_log import AuditLog
from app.models.clinic import Clinic
from app.models.doctor_availability import DoctorAvailability
from app.models.doctor_profile import DoctorProfile
from app.models.patient_profile import Gender, PatientProfile
from app.models.triage import (
    RiskLevel,
    TriageAnswer,
    TriageResult,
    TriageSession,
    TriageStatus,
)
from app.models.user import User, UserRole

__all__ = [
    "Appointment",
    "AppointmentStatus",
    "AuditLog",
    "Clinic",
    "DoctorAvailability",
    "DoctorProfile",
    "Gender",
    "PatientProfile",
    "RiskLevel",
    "TriageAnswer",
    "TriageResult",
    "TriageSession",
    "TriageStatus",
    "User",
    "UserRole",
]
