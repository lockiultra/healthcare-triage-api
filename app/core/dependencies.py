"""FastAPI dependencies: auth + RBAC."""

from collections.abc import Iterable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User, UserRole
from app.repositories.user_repo import UserRepository

_settings = get_settings()
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{_settings.api_v1_prefix}/auth/login",
    auto_error=False,
)


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_db),
) -> User:
    if not token:
        raise UnauthorizedError("Missing bearer token")
    try:
        payload = decode_token(token)
    except ValueError as exc:
        raise UnauthorizedError(str(exc)) from exc
    if payload.get("type") != "access":
        raise UnauthorizedError("Not an access token")
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("Invalid token payload")
    repo = UserRepository(session)
    user = await repo.get(user_id)
    if user is None or user.deleted_at is not None or not user.is_active:
        raise UnauthorizedError("User not found or inactive")
    return user


def require_roles(*allowed: UserRole):
    allowed_set: set[UserRole] = set(allowed)

    async def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_set:
            raise ForbiddenError("Insufficient permissions")
        return user

    return _checker


def roles(*allowed: UserRole) -> Iterable[UserRole]:
    return allowed
