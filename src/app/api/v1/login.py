from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from ...schemas.token import Token
from ...services.user_service import UserService

router = APIRouter(tags=["login"])


@router.post("/login", response_model=Token)
async def login_access_token(formData: Annotated[OAuth2PasswordRequestForm, Depends()]) -> dict[str, str]:
    user = await UserService.authenticate_user(login=formData.username, password=formData.password)
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    return {"accessToken": "dfdfdf", "tokenType": "fff"}
