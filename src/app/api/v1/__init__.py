from fastapi import APIRouter

from .service import router as statusRouter
from .task import router as taskRouter

router = APIRouter(prefix="/v1")

router.include_router(statusRouter)
router.include_router(taskRouter)
