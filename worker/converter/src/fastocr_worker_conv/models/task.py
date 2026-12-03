import uuid

from pydantic import BaseModel, ConfigDict

from .base import DictDumpMixin


class Task(BaseModel, DictDumpMixin):
    model_config = ConfigDict(from_attributes=True)

    id: int
    token: uuid.UUID
    lang: str
    fileIn: str
    outPath: str
    outFormat: str
    saveIn: bool
    saveOut: bool
    parts: int = 0
