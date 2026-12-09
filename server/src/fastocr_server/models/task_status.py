from datetime import UTC, datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.config import settings
from ..core.db import Base
from ..core.models import DictDumpMixin
from .status_code import StatusCode, StatusCodeEnum
from .task import Task


class TaskStatus(Base, DictDumpMixin):
    __tablename__ = "task_status"
    __table_args__ = {"schema": settings.POSTGRES_SCHEMA}

    task: Mapped["Task"] = relationship(  # noqa: F821
        back_populates="status", repr=False, init=False, passive_deletes=True
    )
    taskId: Mapped[BigInteger] = mapped_column(
        ForeignKey(Task.id, ondelete="CASCADE"), name="task_id", primary_key=True
    )
    statusId: Mapped[int] = mapped_column(
        ForeignKey(StatusCode.id),
        name="status_id",
        default=StatusCodeEnum.QUEUED,
        server_default=str(StatusCodeEnum.QUEUED),
    )
    startAt: Mapped[datetime] | None = mapped_column(DateTime(timezone=True), name="start_at", init=False)
    endAt: Mapped[datetime] | None = mapped_column(DateTime(timezone=True), name="end_at", init=False)
    createdAt: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        name="created_at",
        default_factory=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
