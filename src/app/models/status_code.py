from enum import IntEnum

from sqlalchemy import SMALLINT, VARCHAR
from sqlalchemy.orm import mapped_column

from ..core.db import Base


class StatusCodeEnum(IntEnum):
    CREATED = 1
    QUEUED = 2
    INWORK = 3
    CANCELED = 4
    DONE = 5
    ERROR = 6


class StatusCode(Base):
    __tablename__ = "status_code"

    id: int = mapped_column(SMALLINT, primary_key=True)
    code: StatusCodeEnum = mapped_column(VARCHAR(10), nullable=False)
