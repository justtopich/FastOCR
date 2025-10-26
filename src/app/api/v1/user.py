from fastapi import APIRouter, HTTPException, Request

# from ...core.config import settings
from ...schemas.user import UserCreate, UserRead, UserUpdate
from ...services.user_service import UserService

# from fastapi.security import OAuth2PasswordRequestForm


router = APIRouter(prefix="/user", tags=["user"])


@router.post("/add", response_model=UserRead, status_code=201)
async def user_add(request: Request, userCreate: UserCreate) -> UserRead:
    try:
        user = await UserService.create_user(userCreate)
    except NameError as e:
        raise HTTPException(status_code=409, detail=str(e))
    else:
        return user


@router.patch("/{username}", response_model=UserRead, status_code=200)
async def user_update(request: Request, username: str, userUpdate: UserUpdate) -> UserRead:
    username = username.lower()

    try:
        user = await UserService.update_user(username, userUpdate)
    except KeyError as e:
        raise HTTPException(status_code=409, detail=str(e))
    else:
        return user


@router.get("/{username}", response_model=UserRead, status_code=200)
async def user_get(request: Request, username: str) -> UserRead:
    username = username.lower()

    user = await UserService.get_user(username)
    if not user:
        raise HTTPException(status_code=404, detail="not found")

    return user


@router.delete("/{username}", status_code=200)
async def user_delete(request: Request, username: str) -> dict[str, str]:
    username = username.lower()

    try:
        await UserService.delete_user(username)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {"message": "deleted"}
