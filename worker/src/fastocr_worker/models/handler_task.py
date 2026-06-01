import uuid
from typing import List

from pydantic import BaseModel, ConfigDict, Field


class HandlerSubTask(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    handlerTask: "HandlerTask"
    part: int
    file: str
    error: str | None = None


class HandlerTask(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    token: uuid.UUID
    fileIn: str
    saveIn: bool
    parts: int = 0
    partsDone: int = 0
    subTasks: List[HandlerSubTask] = Field(default=[])
    convertDone: bool = False
    error: str | None = None
