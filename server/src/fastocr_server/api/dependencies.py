import logging

from fastapi import Depends, HTTPException, status
from jose import JWTError

from ..core.security import decode_token, oauth2_scheme
from ..models.user import User
from ..services.user_service import UserService

logger = logging.getLogger("security")
WWW_AUTHENTICATE_HEADERS = {"WWW-Authenticate": "Bearer"}


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail, headers=WWW_AUTHENTICATE_HEADERS)


async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    try:
        authData = await decode_token(token)
    except JWTError as e:
        logger.debug("decode security token: %s", e)
        raise _unauthorized("Invalid token")

    sub = authData.get("sub")
    if sub is None:
        raise _unauthorized("Invalid token")

    try:
        userId = int(sub)
    except (TypeError, ValueError):
        raise _unauthorized("Invalid token")

    user = await UserService.get_user(userId=userId)
    if user is None:
        raise _unauthorized("Invalid token")

    if user.disabled:
        raise _unauthorized("User is disabled")

    return user


async def get_current_superuser(user: User = Depends(get_current_user)) -> User:
    if not user.superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not have enough privileges")
    return user
