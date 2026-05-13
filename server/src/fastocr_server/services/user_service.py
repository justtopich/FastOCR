import logging
from typing import Optional

from sqlalchemy.exc import IntegrityError

from ..core.db import dataBase
from ..core.security import validate_password, verify_password
from ..crud.user import UserCRUD
from ..models.user import User
from ..schemas.user import UserCreate, UserUpdate

logger = logging.getLogger("security")


class UserService:

    @staticmethod
    async def create_user(user: UserCreate) -> User:
        async with dataBase.get_session() as session:
            try:
                user = await UserCRUD.create_user(session, user)
            except IntegrityError as e:
                if e.args:
                    if "email" in e.args[0] or "name" in e.args[0]:
                        raise NameError("login or email already exists")
        return user

    @staticmethod
    async def get_user(
        userId: Optional[int] = None, username: Optional[str] = None, userEmail: Optional[str] = None
    ) -> User:
        if username:
            username = username.lower()  # type: ignore
        elif userEmail:
            userEmail = userEmail.lower()  # type: ignore

        async with dataBase.get_session() as session:
            user = await UserCRUD.read_user(session, userId, username or userEmail)

        return user

    @staticmethod
    async def update_user(username: str, userUpdate: UserUpdate) -> User:
        username = username.lower()

        async with dataBase.get_session() as session:
            userDb = await UserCRUD.read_user(session, usernameOrEmail=username)
            if not userDb:
                raise KeyError("User not found")

            if userUpdate.email and await UserCRUD.read_user(session, usernameOrEmail=userUpdate.email):  #
                raise KeyError("Email is already registered")

            if userUpdate.password:
                await validate_password(userUpdate.password)

            user = await UserCRUD.update_user(
                session, userDb.id, userUpdate.email, userUpdate.note, userUpdate.password
            )

        return user

    @staticmethod
    async def delete_user(username: str) -> None:
        username = username.lower()

        async with dataBase.get_session() as session:
            userDb = await UserCRUD.read_user(session, usernameOrEmail=username)
            if not userDb:
                raise KeyError("User not found")

            await UserCRUD.delete_user(session, userDb)

    @staticmethod
    async def disable(user: User) -> None: ...

    @staticmethod
    async def enable(user: User) -> None: ...

    @staticmethod
    async def authenticate_user(userName: str, password: str) -> User | None:
        """

        :param userName: username or email
        :param password: plain
        :return: User if he exists
        """
        async with dataBase.get_session() as session:
            user = await UserCRUD.read_user(session, usernameOrEmail=userName)

            if not user:
                return None
            if not await verify_password(password, user.password):
                return None

            return user
