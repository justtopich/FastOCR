import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from ...core.security import create_access_token
from ...schemas.token import Token
from ...services.user_service import UserService

logger = logging.getLogger("security")
router = APIRouter(tags=["login"])


@router.post("/login", response_model=Token)
async def login_access_token(formData: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    user = await UserService.authenticate_user(userName=formData.username, password=formData.password)
    if not user:
        logger.warning("Failed user login: %s", formData.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = await create_access_token(user)
    logger.info("Success user login: %s", user.name)
    return Token(accessToken=access_token)
