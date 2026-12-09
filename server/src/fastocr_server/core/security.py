import re
from datetime import UTC, datetime, timedelta
from typing import Dict

from argon2 import PasswordHasher
from fastapi.concurrency import run_in_threadpool
from fastapi.security import OAuth2PasswordBearer
from jose import jwt

from ..models.user import User
from .config import settings

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS = settings.REFRESH_TOKEN_EXPIRE_DAYS

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/login")
_hasher = PasswordHasher()


async def get_password_hash(password: str) -> str:
    hashedPassword: str = await run_in_threadpool(_hasher.hash, password.encode())
    return hashedPassword


async def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, plain)
    except Exception:
        return False


async def validate_password(plain: str) -> None:
    """
    password must contain:
        - 1 number (0-9)
        - 1 uppercase letters
        - 1 lowercase letters
        - 1 non-alpha numeric number
        - 8-16 characters with no space
    :param plain: password
    :return:
    """

    # mask: str = r'^(?=.*\d)(?=.*[A-Z])(?=.*[a-z])(?=.*[^\w\d\s:])([^\s]){8,16}$'
    # if re.fullmatch(mask, plain) is None:
    #     raise ValueError('incorrect password')

    if len(plain) < 8 or len(plain) > 16:
        raise ValueError("password must be 8-16 characters")

    if re.match(r".*[A-Z]", plain) is None:
        raise ValueError("password must contain uppercase letters")

    if re.match(r".*[a-z]", plain) is None:
        raise ValueError("password must contain lowercase letters")

    if re.match(r".*\d", plain) is None:
        raise ValueError("password must contain digits")

    if re.match(r".*[^\w\d\s:]", plain) is None:
        raise ValueError("password must contain special symbols")

    if " " in plain:
        raise ValueError("password must be without spaces")


# async def create_refresh_token(user: User) -> None:
#     expire = datetime.now(UTC).replace(tzinfo=None) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
#
#     payload = {"sub": str(user.id), "name": user.name, "exp": expire}
#     ...


async def create_access_token(user: User) -> str:
    expire = datetime.now(UTC).replace(tzinfo=None) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {"sub": str(user.id), "name": user.name, "exp": expire}

    token: str = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


async def decode_token(token: str) -> Dict:
    payload = jwt.decode(token, SECRET_KEY, algorithms=ALGORITHM)
    return payload
