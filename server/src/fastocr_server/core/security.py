import re
from datetime import UTC, datetime, timedelta
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi.concurrency import run_in_threadpool
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from ..models.user import User
from .config import settings

ACCESS_TOKEN_TYPE = "access"
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/login")
_hasher = PasswordHasher()
_dummyHash: str | None = None


async def get_password_hash(password: str) -> str:
    hashedPassword: str = await run_in_threadpool(_hasher.hash, password)
    return hashedPassword


async def get_dummy_hash() -> str:
    global _dummyHash
    if _dummyHash is None:
        _dummyHash = await get_password_hash("dummy-password-for-timing")
    return _dummyHash


async def verify_password(plain: str, hashed: str) -> bool:
    try:
        return await run_in_threadpool(_hasher.verify, hashed, plain)
    except (VerificationError, InvalidHashError):
        return False


def needs_password_rehash(hashed: str) -> bool:
    return _hasher.check_needs_rehash(hashed)


def validate_password(plain: str) -> None:
    """
    password must contain:
        - 1 number (0-9)
        - 1 uppercase letter
        - 1 lowercase letter
        - 1 non-alphanumeric character
        - 8-30 characters with no whitespace
    :param plain: password
    :return:
    """
    if len(plain) < PASSWORD_MIN_LENGTH or len(plain) > PASSWORD_MAX_LENGTH:
        raise ValueError(f"password must be {PASSWORD_MIN_LENGTH}-{PASSWORD_MAX_LENGTH} characters")

    if any(ch.isspace() for ch in plain):
        raise ValueError("password must be without whitespace")

    if re.search(r"[A-Z]", plain) is None:
        raise ValueError("password must contain uppercase letters")

    if re.search(r"[a-z]", plain) is None:
        raise ValueError("password must contain lowercase letters")

    if re.search(r"\d", plain) is None:
        raise ValueError("password must contain digits")

    if re.search(r"[^\w\s]", plain) is None:
        raise ValueError("password must contain special symbols")


async def create_access_token(user: User) -> str:
    now = datetime.now(UTC)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    payload: dict[str, Any] = {
        "sub": str(user.id),
        "name": user.name,
        "type": ACCESS_TOKEN_TYPE,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }

    token: str = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return token


async def decode_token(token: str, expectedType: str = ACCESS_TOKEN_TYPE) -> dict[str, Any]:
    payload: dict[str, Any] = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM],
        options={"require_exp": True, "require_iat": True, "require_sub": True},
    )

    if payload.get("type") != expectedType:
        raise JWTError("Invalid token type")

    return payload
