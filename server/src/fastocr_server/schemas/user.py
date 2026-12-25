from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from ..core.security import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH, validate_password


class UserBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")
    email: EmailStr | None = Field(default=None, examples=["user@example.com"], max_length=100)
    note: str | None = Field(default=None, max_length=300)
    superuser: bool = False

    @field_validator("email", "name", mode="after")
    @classmethod
    def lower_str(cls, val: str | None) -> str | None:
        if val is not None:
            return val.lower()
        return val


class UserUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    email: EmailStr | None = Field(default=None, examples=["user@example.com"], max_length=100)
    note: str | None = Field(default=None, max_length=300)
    password: str | None = Field(
        default=None,
        min_length=PASSWORD_MIN_LENGTH,
        max_length=PASSWORD_MAX_LENGTH,
        examples=["Str1ngst!"],
    )

    @field_validator("email", mode="after")
    @classmethod
    def lower_email(cls, val: str | None) -> str | None:
        if val is not None:
            return val.lower()
        return val

    @field_validator("password", mode="after")
    @classmethod
    def check_password(cls, val: str | None) -> str | None:
        if val is not None:
            validate_password(val)
        return val


class UserCreate(UserBase):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    password: str = Field(
        ...,
        min_length=PASSWORD_MIN_LENGTH,
        max_length=PASSWORD_MAX_LENGTH,
        examples=["Str1ngst!"],
    )

    @field_validator("password", mode="after")
    @classmethod
    def check_password(cls, val: str) -> str:
        validate_password(val)
        return val


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    id: int
    createdAt: datetime
    updatedAt: datetime | None


class UserInDB(UserRead):
    password: str
    disabled: bool
