from fastapi import APIRouter, Depends, HTTPException, status

from ...schemas.user import UserCreate, UserRead, UserUpdate
from ...services.user_service import UserService
from ..dependencies import get_current_superuser

router = APIRouter(prefix="/user", tags=["user"])


@router.post("/add", response_model=UserRead, status_code=201, dependencies=[Depends(get_current_superuser)])
async def user_add(userCreate: UserCreate) -> UserRead:
    try:
        user = await UserService.create_user(userCreate)
    except NameError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    else:
        return user


@router.patch("/{username}", response_model=UserRead, status_code=200, dependencies=[Depends(get_current_superuser)])
async def user_update(username: str, userUpdate: UserUpdate) -> UserRead:
    username = username.lower()

    try:
        user = await UserService.update_user(username, userUpdate)
    except KeyError as e:
        code = status.HTTP_404_NOT_FOUND if "not found" in str(e).lower() else status.HTTP_409_CONFLICT
        raise HTTPException(status_code=code, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))
    else:
        return user


@router.get(
    "/{username}",
    response_model=UserRead,
    status_code=200,
    dependencies=[Depends(get_current_superuser)],
)
async def user_get(username: str) -> UserRead:
    username = username.lower()

    user = await UserService.get_user(username=username)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")

    return user


@router.delete("/{username}", status_code=200, dependencies=[Depends(get_current_superuser)])
async def user_delete(username: str) -> dict[str, str]:
    username = username.lower()

    try:
        await UserService.delete_user(username)
    except KeyError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    return {"message": "deleted"}
