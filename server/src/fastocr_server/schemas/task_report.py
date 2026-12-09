import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer, field_validator

from ..models.status_code import StatusCodeEnum


class TaskReport(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    taskId: int
    token: uuid.UUID
    statusCode: StatusCodeEnum
    statusDesc: str | None
    startAt: datetime | None
    endAt: datetime | None
    workerName: str | None

    @field_serializer("startAt", "endAt")
    def serialize_dt(self, val: datetime | None) -> str | None:
        if val is not None:
            return val.isoformat()

    @field_validator("startAt", "endAt", mode="before")
    @classmethod
    def validate_dt(cls, val: str) -> datetime | None:
        if val:
            return datetime.fromisoformat(val)
        else:
            return None

    @field_validator("statusDesc", mode="before")
    @classmethod
    def validate_status(cls, val: str) -> str | None:
        if val:
            return val
        else:
            return None
