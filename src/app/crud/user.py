import datetime

from pydantic import validate_email
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.security import get_password_hash
from ..models.user import User
from ..schemas.user import UserCreate


class UserCRUD:
    @staticmethod
    async def create_user(session: AsyncSession, userCreate: UserCreate) -> User:
        user = User(**userCreate.model_dump())
        user.password = await get_password_hash(user.password)

        session.add(user)
        await session.commit()
        return user

    @staticmethod
    async def read_user(session: AsyncSession, usernameOrEmail: str) -> User:
        if "@" in usernameOrEmail:
            query = select(User).where(User.email == usernameOrEmail)
        else:
            query = select(User).where(User.name == usernameOrEmail)

        user = await session.scalar(query)
        return user

    @staticmethod
    async def update_user(
        session: AsyncSession,
        userId: int,
        email: str | None = None,
        note: str | None = None,
        password: str | None = None,
    ) -> User:
        user = await session.scalar(select(User).where(User.id == userId))

        if email is not None:
            validate_email(email)
            user.email = email

        if note is not None:
            user.note = note

        if password is not None:
            user.password = await get_password_hash(password)

        user.updatedAt = datetime.datetime.now()
        await session.commit()
        return user

    @staticmethod
    async def delete_user(session: AsyncSession, user: User) -> None:
        query = delete(User).where(User.id == user.id)
        result = await session.execute(query)
        await session.commit()

        if result is None:
            raise ValueError("Result is None")
