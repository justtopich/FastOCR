from fastapi import APIRouter

from .v1 import router as routerV1

router = APIRouter(prefix="/api")
router.include_router(routerV1)
