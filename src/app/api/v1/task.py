from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.db import async_get_session
from ...crud.task import create_task, read_task, status_task
from ...schemas.task import TaskCreate, TaskRead, TaskStatusRead

router = APIRouter(prefix="/task", tags=["task"])


@router.post("/start", status_code=201, response_model=TaskRead)
async def task_start(
    request: Request,
    post: TaskCreate,
    session: AsyncSession = Depends(async_get_session),
) -> TaskRead:
    taskRead = await create_task(session, post)

    return taskRead


@router.get("/read", status_code=200, response_model=TaskRead)
async def task_read(
    request: Request,
    token: str | None = None,
    # id: int = None,
    session: AsyncSession = Depends(async_get_session),
) -> TaskRead:
    # if id is not None and token is not None:
    #     raise HTTPException(status_code=422, detail='id and token together is not allowed')
    #
    # if id is None and token is None:
    #     raise HTTPException(status_code=422, detail='empty id or token parameter')

    taskRead = await read_task(session, pk=None, token=token)

    if taskRead is None:
        raise HTTPException(status_code=404, detail="not found")
    else:
        return taskRead


@router.get("/status", status_code=200, response_model=TaskStatusRead)
async def task_status(
    request: Request,
    token: str | None = None,
    # id: int = None,
    session: AsyncSession = Depends(async_get_session),
) -> TaskStatusRead:
    # if id is not None and token is not None:
    #     raise HTTPException(status_code=422, detail='id and token together is not allowed')
    #
    # if id is None and token is None:
    #     raise HTTPException(status_code=422, detail='empty id or token parameter')

    taskStatusRead = await status_task(session, pk=None, token=token)

    if taskStatusRead is None:
        raise HTTPException(status_code=404, detail="not found")
    else:
        return taskStatusRead
