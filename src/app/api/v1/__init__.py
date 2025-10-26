from fastapi import APIRouter

from .login import router as loginRouter
from .service import router as statusRouter
from .task import router as taskRouter
from .user import router as userRouter

router = APIRouter(prefix="/v1")

router.include_router(statusRouter)
router.include_router(taskRouter)
router.include_router(userRouter)
router.include_router(loginRouter)
