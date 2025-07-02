import uuid

from sqlalchemy import UUID, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.db import Base
from ..core.models import DictDumpMixin


class TaskToken(Base, DictDumpMixin):
    __tablename__ = "task_token"

    task: Mapped["Task"] = relationship(back_populates="token", init=False, repr=False)  # noqa: F821
    taskId: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), name="task_id", primary_key=True)
    token: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), index=True, nullable=False, default_factory=uuid.uuid4
    )
