import uuid
from datetime import UTC, datetime

from sqlalchemy import UUID, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from ..core.db import Base
from ..core.models import DictDumpMixin
from .status_code import StatusCodeEnum


class TaskStatus(Base, DictDumpMixin):
    __tablename__ = "task_status"

    taskId: Mapped[int] = mapped_column(ForeignKey("task.id"), name="task_id", primary_key=True)
    statusId: Mapped[str] = mapped_column(
        ForeignKey("status_code.id"), name="status_id", default=StatusCodeEnum.CREATED
    )
    startAt: Mapped[datetime] | None = mapped_column(DateTime(timezone=True), name="start_at", init=False)
    endAt: Mapped[int] | None = mapped_column(DateTime(timezone=True), name="end_at", init=False)
    createdAt: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        name="created_at",
        default_factory=lambda: datetime.now(UTC),
    )
    token: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), index=True, nullable=False, default_factory=uuid.uuid4
    )
