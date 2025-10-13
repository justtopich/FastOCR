from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    name: str = Field(str, min_length=3, max_length=30, pattern=r"^[a-z0-9]+$")
    email: EmailStr = Field(str, examples=["user@example.com"])
    note: str | None = Field(str, max_length=300)


class UserCreate(UserBase):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    password: str = Field(str, min_length=5, max_length=30)


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    id: int
    createdAt: datetime
    updatedAt: datetime | None


class UserInDB(UserRead):
    hashed_password: str
    disabled: bool
