from sqlalchemy.ext.asyncio import AsyncSession

from ..core.security import get_password_hash
from ..models.user import User
from ..schemas.user import UserCreate


class UserCRUD:
    @staticmethod
    async def create(session: AsyncSession, userCreate: UserCreate) -> User:
        user = User(**userCreate.model_dump())
        user.password = get_password_hash(user.password)

        session.add(user)
        await session.commit()
        # await session.refresh(user, ["id", "disabled", "createdAt"])
        return user

    @staticmethod
    async def read(session: AsyncSession, username: str, password: str, email: str | None = None) -> User: ...

    @staticmethod
    async def update(session: AsyncSession, username: str, password: str, email: str | None = None) -> User: ...

    @staticmethod
    async def delete(session: AsyncSession, user: User) -> None: ...
