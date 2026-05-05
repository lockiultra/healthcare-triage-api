"""Auth service: registration, login, refresh."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.patient_profile import PatientProfile
from app.models.user import User, UserRole
from app.repositories.user_repo import UserRepository
from app.schemas.auth import RegisterRequest, TokenResponse


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def register(self, data: RegisterRequest) -> User:
        existing = await self.users.get_by_email(data.email)
        if existing is not None:
            raise ConflictError("User with this email already exists")
        # In the MVP only patients self-register; doctor/admin go via /admin.
        if data.role != UserRole.PATIENT:
            raise ConflictError("Only patients can self-register")
        user = User(
            email=data.email,
            password_hash=hash_password(data.password),
            full_name=data.full_name,
            role=UserRole.PATIENT,
        )
        await self.users.add(user)
        # Always create the patient profile so triage can be started immediately.
        profile = PatientProfile(
            user_id=user.id,
            date_of_birth=data.date_of_birth,
            gender=data.gender,
        )
        self.session.add(profile)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def login(self, email: str, password: str) -> TokenResponse:
        user = await self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid credentials")
        if not user.is_active:
            raise UnauthorizedError("Account is disabled")
        return self._issue_tokens(user)

    async def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token)
        except ValueError as exc:
            raise UnauthorizedError(str(exc)) from exc
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Not a refresh token")
        user = await self.users.get(payload["sub"])
        if user is None or not user.is_active:
            raise UnauthorizedError("Account not found or disabled")
        return self._issue_tokens(user)

    def _issue_tokens(self, user: User) -> TokenResponse:
        settings = get_settings()
        return TokenResponse(
            access_token=create_access_token(user.id, user.role.value),
            refresh_token=create_refresh_token(user.id, user.role.value),
            expires_in=settings.access_token_expire_minutes * 60,
        )
