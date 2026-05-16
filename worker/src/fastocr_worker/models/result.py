import uuid
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, field_serializer

from .base import DictDumpMixin
from .status_code import StatusCodeEnum


class TextLine(BaseModel):
    text: str
    confidence: Optional[float]
    # bbox: List[float] # Uncomment if bbox is needed


class TaskResult(BaseModel, DictDumpMixin):
    model_config = ConfigDict(from_attributes=True)

    taskId: int
    token: uuid.UUID
    statusCode: StatusCodeEnum
    statusDesc: Optional[str] = None
    startAt: Optional[datetime] = None
    endAt: Optional[datetime] = None
    results: Optional[List[TextLine]] = None

    @field_serializer("statusCode")
    def serialize_status(self, val: StatusCodeEnum) -> str:
        return val.name

    @field_serializer("startAt", "endAt")
    def serialize_dt(self, val: Optional[datetime]) -> Optional[str]:
        if val is not None:
            return val.isoformat()
        return None
