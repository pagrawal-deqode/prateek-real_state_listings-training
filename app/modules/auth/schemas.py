from pydantic import BaseModel, EmailStr, Field

from app.common.enums import UserStatus


class RegisterRequest(BaseModel):
    first_name: str = Field(min_length=2, max_length=150)
    middle_name: str | None = Field(default=None, max_length=150)
    last_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: str = Field(pattern=r"^\d{10}$")
    password: str = Field(min_length=8, max_length=72)
    role: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class RegistrationResponse(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: EmailStr
    role: str
    status: UserStatus