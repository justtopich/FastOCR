from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from ...schemas.token import Token

router = APIRouter(tags=["login"])


@router.post("/login", response_model=Token)
async def login_access_token(formData: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    # user = await authenticate_user(username_or_email=form_data.username, password=form_data.password, db=db)
    # if not user:
    #     raise HTTPException(status_code=400, detail="Incorrect username or password")
    return {"accessToken": "dfdfdf", "tokenType": "fff"}
