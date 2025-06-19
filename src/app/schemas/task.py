import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class TaskCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    lang: str = Field(str, max_length=5, min_length=2)
    fileIn: str = Field(str, max_length=255, min_length=2)
    outPath: str = Field(str, max_length=255, min_length=2)
    outFormat: str = Field(str, max_length=5, min_length=2)
    saveIn = Annotated[bool, Field(default=False)]
    saveOut = Annotated[bool, Field(default=False)]


class TaskStatusReadBase(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    token: uuid.UUID
    statusCode: str
    createdAt: datetime
    startAt: datetime | None
    endAt: datetime | None


class TaskStatusRead(TaskStatusReadBase):
    # taskId: int
    pass


class TaskRead(TaskCreate, TaskStatusReadBase):
    # id: int
    pass
