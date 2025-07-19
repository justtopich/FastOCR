from enum import IntEnum

from sqlalchemy import SMALLINT, VARCHAR
from sqlalchemy.orm import mapped_column

from ..core.config import settings
from ..core.db import Base


class StatusCodeEnum(IntEnum):
    QUEUED = 1
    INWORK = 2
    CANCELED = 3
    DONE = 4
    ERROR = 5


class StatusCode(Base):
    __tablename__ = "status_code"
    __table_args__ = {"schema": settings.POSTGRES_SCHEMA}

    id: int = mapped_column(SMALLINT, primary_key=True)
    code: StatusCodeEnum = mapped_column(VARCHAR(10), nullable=False)
