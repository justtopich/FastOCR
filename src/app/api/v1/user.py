from fastapi import APIRouter, Depends, HTTPException, Request

from ...core.security import oauth2_scheme
from ...models.user import User
from ...schemas.user import UserCreate, UserRead, UserUpdate
from ...services.user_service import UserService
from ..dependencies import get_current_superuser

router = APIRouter(prefix="/user", tags=["user"])


@router.post("/add", response_model=UserRead, status_code=201, dependencies=[Depends(oauth2_scheme)])
async def user_add(
    request: Request, userCreate: UserCreate, clientUser: User = Depends(get_current_superuser)
) -> UserRead:
    try:
        user = await UserService.create_user(userCreate)
    except NameError as e:
        raise HTTPException(status_code=409, detail=str(e))
    else:
        return user


@router.patch("/{username}", response_model=UserRead, status_code=200, dependencies=[Depends(oauth2_scheme)])
async def user_update(
    request: Request, username: str, userUpdate: UserUpdate, clientUser: User = Depends(get_current_superuser)
) -> UserRead:
    username = username.lower()

    try:
        user = await UserService.update_user(username, userUpdate)
    except KeyError as e:
        raise HTTPException(status_code=409, detail=str(e))
    else:
        return user


@router.get(
    "/{username}",
    response_model=UserRead,
    status_code=200,
    dependencies=[Depends(get_current_superuser), Depends(oauth2_scheme)],
)
async def user_get(
    request: Request,
    username: str,
) -> UserRead:
    username = username.lower()

    user = await UserService.get_user(username=username)
    if not user:
        raise HTTPException(status_code=404, detail="not found")

    return UserRead(**user.to_dict())


@router.delete("/{username}", status_code=200, dependencies=[Depends(oauth2_scheme)])
async def user_delete(
    request: Request, username: str, clientUser: User = Depends(get_current_superuser)
) -> dict[str, str]:
    username = username.lower()

    try:
        await UserService.delete_user(username)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {"message": "deleted"}
