import logging

from ..core.db import dataBase
from ..crud.user import UserCRUD
from ..models.user import User
from ..schemas.user import UserCreate

logger = logging.getLogger("security")


class UserService:

    @staticmethod
    async def create_user(user: UserCreate) -> User:
        async with dataBase.get_session() as session:
            user = await UserCRUD.create(session, user)
        return user

    @staticmethod
    async def disable(user: User) -> None: ...

    @staticmethod
    async def enable(user: User) -> None: ...
