from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_serializer


class UserBase(BaseModel):
    name: str = Field(str, min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")
    email: EmailStr | None = Field(str, examples=["user@example.com"], max_length=100)
    note: str | None = Field(str, max_length=300)
    superuser: bool

    @field_serializer("email", "name")
    def lower_str(self, val: str) -> str:
        if val is not None:
            return val.lower()


class UserUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    email: EmailStr | None = Field(default=None, examples=["user@example.com"], max_length=100)
    note: str | None = Field(default=None, max_length=300)
    password: str | None = Field(
        default=None,
        min_length=8,
        max_length=30,
        pattern=r"^.{8,}|[0-9]+|[A-Z]+|[a-z]+|[^a-zA-Z0-9]+$",
        examples=["Str1ngst!"],
    )


class UserCreate(UserBase):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    password: str = Field(
        str,
        min_length=8,
        max_length=30,
        pattern=r"^.{8,16}|[0-9]+|[A-Z]+|[a-z]+|[^a-zA-Z0-9]+$",
        examples=["Str1ngst!"],
    )


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    id: int
    createdAt: datetime
    updatedAt: datetime | None


class UserInDB(UserRead):
    hashed_password: str
    disabled: bool
