import uuid

from sqlalchemy import UUID, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from ..core.db import Base
from ..core.models import DictDumpMixin


class TaskToken(Base, DictDumpMixin):
    __tablename__ = "task_token"

    taskId: Mapped[int] = mapped_column(ForeignKey("task.id"), name="task_id", primary_key=True)
    token: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), index=True, nullable=False, default_factory=uuid.uuid4
    )
