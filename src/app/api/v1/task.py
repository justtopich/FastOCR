import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.db import async_get_session
from ...schemas.task import TaskCreate, TaskRead, TaskStatusRead
from ...schemas.worker import Worker
from ...services.task_service import taskService

router = APIRouter(prefix="/task", tags=["task"])


@router.post("/start", status_code=201, response_model=TaskRead)
async def task_start(
    request: Request,
    post: TaskCreate,
    session: AsyncSession = Depends(async_get_session),
) -> TaskRead:
    taskRead = await taskService.create_task(session, post)

    return taskRead


@router.get("/read", status_code=200, response_model=TaskRead)
async def task_read(
    request: Request,
    token: uuid.UUID,
    session: AsyncSession = Depends(async_get_session),
) -> TaskRead:
    taskRead = await taskService.get_task(session, token=token)

    if taskRead is None:
        raise HTTPException(status_code=404, detail="not found")
    else:
        return taskRead


@router.get("/status", status_code=200, response_model=TaskStatusRead)
async def task_status(
    request: Request,
    token: uuid.UUID,
    session: AsyncSession = Depends(async_get_session),
) -> TaskStatusRead:
    worker = Worker(name="olo", lang=["gg"], threads=3)
    await taskService.register_worker(worker)

    taskStatusRead = await taskService.get_task_status(session, token=token)

    if taskStatusRead is None:
        raise HTTPException(status_code=404, detail="not found")
    else:
        return taskStatusRead
