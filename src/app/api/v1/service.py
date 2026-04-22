import datetime as dtime

from fastapi import APIRouter, Depends

from ...core.config import UPTIME, settings
from ...core.security import oauth2_scheme
from ...schemas.svc_status import SvcStatus

router = APIRouter(prefix="/service", tags=["status"])


@router.get("/status", status_code=200, response_model=SvcStatus, dependencies=[Depends(oauth2_scheme)])
async def get_status() -> SvcStatus:
    return SvcStatus(
        product=settings.APP_NAME,
        version=settings.APP_VERSION,
        uptime=str(dtime.datetime.now() - UPTIME).split(".")[0],
    )
