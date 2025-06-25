import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class TaskCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    lang: str = Field(str, max_length=5, min_length=2)
    fileIn: str = Field(str, max_length=255, min_length=2)
    outPath: str = Field(str, max_length=255, min_length=2)
    outFormat: str = Field(str, max_length=5, min_length=2)
    saveIn: Annotated[bool, Field(default=False)]
    saveOut: Annotated[bool, Field(default=False)]


class TaskStatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    token: uuid.UUID
    statusCode: str
    createdAt: datetime
    startAt: datetime | None
    endAt: datetime | None

    @field_serializer("createdAt", "startAt", "endAt")
    def serialize_dt(self, val: datetime | None) -> str | None:
        if val is not None:
            return val.isoformat()


class TaskRead(TaskCreate, TaskStatusRead):
    pass
