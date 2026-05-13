from datetime import UTC, datetime

from sqlalchemy import BigInteger, Boolean, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from ..core.config import settings
from ..core.db import Base
from ..core.models import DictDumpMixin


class User(Base, DictDumpMixin):
    __tablename__ = "user"
    __table_args__ = {"schema": settings.POSTGRES_SCHEMA}

    id: Mapped[BigInteger] = mapped_column(BigInteger, primary_key=True, autoincrement=True, init=False)
    name: Mapped[str] = mapped_column(String(40), unique=True)
    email: Mapped[str] | None = mapped_column(String(100), unique=True)
    note: Mapped[str] | None = mapped_column(String(300))
    password: Mapped[str] = mapped_column(String(300))
    disabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="False")
    superuser: Mapped[bool] = mapped_column(Boolean, default=False, server_default="False")
    createdAt: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        name="created_at",
        default_factory=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
    updatedAt: Mapped[datetime] | None = mapped_column(DateTime(timezone=True), name="updated_at", init=False)
