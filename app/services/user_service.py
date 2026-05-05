"""User profile service."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.user import UserUpdate


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def update_self(self, user: User, data: UserUpdate) -> User:
        if data.full_name is not None:
            user.full_name = data.full_name
        if data.phone is not None:
            user.phone = data.phone
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def soft_delete_self(self, user: User) -> None:
        from datetime import UTC, datetime

        user.is_active = False
        user.deleted_at = datetime.now(UTC)
        await self.session.commit()

    async def get(self, user_id) -> User:
        u = await self.users.get(user_id)
        if u is None or u.deleted_at is not None:
            raise NotFoundError("User not found")
        return u
