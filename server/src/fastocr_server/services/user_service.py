import logging

from sqlalchemy.exc import IntegrityError

from ..core.db import dataBase
from ..core.security import (
    get_dummy_hash,
    get_password_hash,
    needs_password_rehash,
    validate_password,
    verify_password,
)
from ..crud.user import UserCRUD
from ..models.user import User
from ..schemas.user import UserCreate, UserUpdate

logger = logging.getLogger("security")


class UserService:

    @staticmethod
    async def create_user(userCreate: UserCreate) -> User:
        async with dataBase.get_session() as session:
            try:
                user = await UserCRUD.create_user(session, userCreate)
            except IntegrityError as e:
                errMsg = str(e.orig).lower() if e.orig is not None else str(e).lower()
                if "email" in errMsg or "name" in errMsg:
                    raise NameError("login or email already exists") from e
                raise
        return user

    @staticmethod
    async def get_user(
        userId: int | None = None, username: str | None = None, userEmail: str | None = None
    ) -> User | None:
        identifier = username or userEmail
        if identifier is not None:
            identifier = identifier.lower()

        async with dataBase.get_session() as session:
            user = await UserCRUD.read_user(session, userId, identifier)

        return user

    @staticmethod
    async def update_user(username: str, userUpdate: UserUpdate) -> User:
        username = username.lower()

        async with dataBase.get_session() as session:
            userDb = await UserCRUD.read_user(session, usernameOrEmail=username)
            if not userDb:
                raise KeyError("User not found")

            if userUpdate.email is not None:
                normalizedEmail = userUpdate.email.lower()
                existingUser = await UserCRUD.read_user(session, usernameOrEmail=normalizedEmail)
                if existingUser is not None and existingUser.id != userDb.id:
                    raise KeyError("Email is already registered")

            if userUpdate.password is not None:
                validate_password(userUpdate.password)

            user = await UserCRUD.update_user(
                session, userDb.id, userUpdate.email, userUpdate.note, userUpdate.password
            )
            if user is None:
                raise KeyError("User not found")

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
        :return: User if credentials are valid and account is active
        """
        async with dataBase.get_session() as session:
            user = await UserCRUD.read_user(session, usernameOrEmail=userName.lower())

            if not user:
                await verify_password(password, await get_dummy_hash())
                return None

            if not await verify_password(password, user.password):
                return None

            if user.disabled:
                return None

            if needs_password_rehash(user.password):
                newHash = await get_password_hash(password)
                await UserCRUD.update_password_hash(session, user, newHash)

            return user
