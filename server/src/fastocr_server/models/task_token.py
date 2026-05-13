import uuid

from sqlalchemy import UUID, BigInteger, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.config import settings
from ..core.db import Base
from ..core.models import DictDumpMixin
from .task import Task


class TaskToken(Base, DictDumpMixin):
    __tablename__ = "task_token"
    __table_args__ = {"schema": settings.POSTGRES_SCHEMA}

    task: Mapped["Task"] = relationship(  # noqa: F821
        back_populates="token", init=False, repr=False, passive_deletes=True
    )
    taskId: Mapped[BigInteger] = mapped_column(
        ForeignKey(Task.id, ondelete="CASCADE"), name="task_id", primary_key=True
    )
    token: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), index=True, nullable=False, default_factory=uuid.uuid4
    )
