from typing import Annotated

from pydantic import BaseModel, Field


class SvcStatus(BaseModel):
    product: str
    version: Annotated[str, Field(examples=["v1.0.0"])]
    uptime: Annotated[str, Field(examples=["995 days, 4:23:59", "4:24:42"])]
