import uuid

from fastapi import APIRouter, Depends, HTTPException, Request

from ...schemas.task import TaskCreate, TaskRead, TaskStatusRead
from ...services.task_service import taskService
from ..dependencies import get_current_user

router = APIRouter(prefix="/task", tags=["task"])


@router.post("/start", status_code=201, response_model=TaskRead, dependencies=[Depends(get_current_user)])
async def task_start(request: Request, post: TaskCreate) -> TaskRead:
    taskRead = await taskService.create_task(post)
    return taskRead


@router.get("/read", status_code=200, response_model=TaskRead, dependencies=[Depends(get_current_user)])
async def task_read(request: Request, token: uuid.UUID) -> TaskRead:
    taskRead = await taskService.get_task(token=token)

    if taskRead is None:
        raise HTTPException(status_code=404, detail="not found")
    else:
        return taskRead


@router.get("/status", status_code=200, response_model=TaskStatusRead, dependencies=[Depends(get_current_user)])
async def task_status(request: Request, token: uuid.UUID) -> TaskStatusRead:
    # worker = Worker(name="olo", lang=["gg"], threads=3)
    # await taskService.register_worker(worker)

    taskStatusRead = await taskService.get_task_status(token=token)

    if taskStatusRead is None:
        raise HTTPException(status_code=404, detail="not found")
    else:
        return taskStatusRead
