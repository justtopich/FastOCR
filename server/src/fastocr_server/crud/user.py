import logging
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.security import get_password_hash
from ..models.user import User
from ..schemas.user import UserCreate

logger = logging.getLogger("database")


class UserCRUD:
    @staticmethod
    async def create_user(session: AsyncSession, userCreate: UserCreate) -> User:
        user = User(**userCreate.model_dump())
        user.password = await get_password_hash(user.password)

        session.add(user)
        await session.commit()
        return user

    @staticmethod
    async def read_user(
        session: AsyncSession, userId: int | None = None, usernameOrEmail: str | None = None
    ) -> User | None:
        if userId is not None:
            query = select(User).where(User.id == userId)
        elif usernameOrEmail is not None:
            normalized = usernameOrEmail.lower()
            if "@" in normalized:
                query = select(User).where(User.email == normalized)
            else:
                query = select(User).where(User.name == normalized)
        else:
            return None

        user = await session.scalar(query)
        return user

    @staticmethod
    async def update_user(
        session: AsyncSession,
        userId: int,
        email: str | None = None,
        note: str | None = None,
        password: str | None = None,
    ) -> User | None:
        user = await session.scalar(select(User).where(User.id == userId))
        if user is None:
            return None

        if email is not None:
            user.email = email.lower()

        if note is not None:
            user.note = note

        if password is not None:
            user.password = await get_password_hash(password)

        user.updatedAt = datetime.now(UTC)
        await session.commit()
        return user

    @staticmethod
    async def update_password_hash(session: AsyncSession, user: User, newHash: str) -> None:
        user.password = newHash
        await session.commit()

    @staticmethod
    async def delete_user(session: AsyncSession, user: User) -> None:
        query = delete(User).where(User.id == user.id)
        result = await session.execute(query)
        await session.commit()

        if result.rowcount == 0:
            raise KeyError("User not found")
