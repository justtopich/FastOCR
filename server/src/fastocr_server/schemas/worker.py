from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class Worker(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    name: str = Field(str, max_length=255, min_length=2)
    lang: list[Annotated[str, Field(min_length=2, max_length=5)]]
    threads: Annotated[int, Field(gt=1)]
