from sqlalchemy import BigInteger, Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.config import settings
from ..core.db import Base
from ..core.models import DictDumpMixin


class Task(Base, DictDumpMixin):
    __tablename__ = "task"
    __table_args__ = {"schema": settings.POSTGRES_SCHEMA}

    status: Mapped["TaskStatus"] = relationship(  # noqa: F821
        back_populates="task", cascade="all, delete", init=False, repr=False, passive_deletes=True
    )

    token: Mapped["TaskToken"] = relationship(  # noqa: F821
        back_populates="task", cascade="all, delete", init=False, repr=False, passive_deletes=True
    )

    id: Mapped[BigInteger] = mapped_column(BigInteger, primary_key=True, autoincrement=True, init=False)
    lang: Mapped[str] = mapped_column(String(5), nullable=False)
    fileIn: Mapped[str] = mapped_column(String(255), name="file_in", nullable=False)
    outPath: Mapped[str] = mapped_column(String(255), name="out_path", nullable=False)
    outFormat: Mapped[str] = mapped_column(String(5), name="out_format", nullable=False)
    saveIn: Mapped[bool] = mapped_column(
        Boolean, name="save_in", nullable=False, default=False, server_default="False"
    )
    saveOut: Mapped[bool] = mapped_column(
        Boolean, name="save_out", nullable=False, default=False, server_default="False"
    )
