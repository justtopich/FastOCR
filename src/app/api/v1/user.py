from fastapi import APIRouter, Request

# from ...core.config import settings
from ...schemas.user import UserCreate, UserRead
from ...services.user_service import UserService

# from fastapi.security import OAuth2PasswordRequestForm


router = APIRouter(prefix="/user", tags=["user"])


@router.post("/add", response_model=UserRead, status_code=201)
async def login_access_token(request: Request, userCreate: UserCreate) -> UserRead:
    user = await UserService.create_user(userCreate)
    userRead = UserRead(**user.to_dict())
    return userRead
