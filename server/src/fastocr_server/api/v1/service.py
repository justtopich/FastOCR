import datetime as dtime

from fastapi import APIRouter, Depends

from ...core.config import UPTIME, settings
from ...schemas.svc_status import SvcStatus
from ..dependencies import get_current_user

router = APIRouter(prefix="/service", tags=["status"])


@router.get("/status", status_code=200, response_model=SvcStatus, dependencies=[Depends(get_current_user)])
async def get_status() -> SvcStatus:
    return SvcStatus(
        product=settings.APP_NAME,
        version=settings.APP_VERSION,
        uptime=str(dtime.datetime.now() - UPTIME).split(".")[0],
    )
