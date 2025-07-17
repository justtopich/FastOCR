from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.db import Base
from ..core.models import DictDumpMixin
from .status_code import StatusCodeEnum


class TaskStatus(Base, DictDumpMixin):
    __tablename__ = "task_status"

    task: Mapped["Task"] = relationship(  # noqa: F821
        back_populates="status", repr=False, init=False, passive_deletes=True
    )
    taskId: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), name="task_id", primary_key=True)
    statusId: Mapped[int] = mapped_column(
        ForeignKey("status_code.id"), name="status_id", default=StatusCodeEnum.QUEUED
    )
    startAt: Mapped[datetime] | None = mapped_column(DateTime(timezone=True), name="start_at", init=False)
    endAt: Mapped[int] | None = mapped_column(DateTime(timezone=True), name="end_at", init=False)
    createdAt: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        name="created_at",
        default_factory=lambda: datetime.now(UTC),
    )
