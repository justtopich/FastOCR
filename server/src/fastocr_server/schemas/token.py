from pydantic import BaseModel, ConfigDict, Field


class Token(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    accessToken: str = Field(serialization_alias="access_token")
    refreshToken: str | None = Field(serialization_alias="refresh_token", default=None)
    tokenType: str = Field(serialization_alias="token_type", default="bearer")
