from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..core.config import settings
from ..core.db import Base
from ..core.models import DictDumpMixin


class User(Base, DictDumpMixin):
    __tablename__ = "user"
    __table_args__ = {"schema": settings.POSTGRES_SCHEMA}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, init=False)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] | None = mapped_column(String(80))
    note: Mapped[str] | None = mapped_column(String(300))
    password: Mapped[str] = mapped_column(String(256))
    disabled: Mapped[bool] = mapped_column(Boolean, default=False)
    createdAt: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        name="created_at",
        default_factory=lambda: datetime.now(UTC),
    )
    updatedAt: Mapped[datetime] | None = mapped_column(DateTime(timezone=True), name="updated_at", init=False)
