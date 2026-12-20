"""Validated identity and authentication API contracts."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from app.core.calendars import parse_api_date


class PatientRegistration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    mobile: str = Field(min_length=10, max_length=16)
    birth_date: date
    marital_status: str | None = Field(default=None, max_length=20)
    referrer_name: str | None = Field(default=None, max_length=200)
    password: SecretStr = Field(min_length=12, max_length=200)
    password_confirmation: SecretStr = Field(min_length=12, max_length=200)

    @field_validator("birth_date", mode="before")
    @classmethod
    def parse_birth_date(cls, value: str | date) -> date:
        return parse_api_date(value)

    @field_validator("first_name", "last_name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank")
        return value


class AdminLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=80)
    password: SecretStr


class PatientLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mobile: str = Field(min_length=10, max_length=16)
    password: SecretStr


class TokenRefresh(BaseModel):
    model_config = ConfigDict(extra="forbid")
    refresh_token: SecretStr


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: SecretStr
    new_password: SecretStr = Field(min_length=12, max_length=200)


class RecoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mobile: str = Field(min_length=10, max_length=16)


class RecoveryComplete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mobile: str = Field(min_length=10, max_length=16)
    code: str = Field(min_length=6, max_length=6)
    new_password: SecretStr = Field(min_length=12, max_length=200)


class MobileChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mobile: str = Field(min_length=10, max_length=16)


class MobileChangeVerify(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=6, max_length=6)


class UserPublic(BaseModel):
    id: int
    first_name: str
    last_name: str
    mobile: str | None
    role: str
    status: str
    created_at: datetime


class RegistrationResponse(BaseModel):
    user: UserPublic
    message: str
