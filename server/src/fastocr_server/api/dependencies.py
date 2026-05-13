import logging

from fastapi import Depends, HTTPException, Request, status
from jose import JWTError

from ..core.security import decode_token
from ..models.user import User
from ..services.user_service import UserService

logger = logging.getLogger("")


def get_token(request: Request) -> str:
    # token = request.cookies.get('users_access_token')
    token = request.headers.get("Authorization")

    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token not found")
    return token[7:]


async def get_current_user(token: str = Depends(get_token)) -> User:
    try:
        authData = await decode_token(token)
    except JWTError as e:
        logging.debug("decode security token: %s" % e)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    userId = int(authData["sub"])
    user = await UserService.get_user(userId=userId)
    return user


async def get_current_superuser(user: User = Depends(get_current_user)) -> User:
    if not user.superuser:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User do not have enough privileges")
    return user
