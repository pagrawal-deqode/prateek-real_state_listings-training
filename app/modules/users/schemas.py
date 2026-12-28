from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.common.enums import UserStatus

class UserRegister(BaseModel):
    first_name: str = Field(min_length=2, max_length=150)
    middle_name: str | None = Field(default=None, max_length=150)
    last_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8)
    phone: str = Field(pattern=r"^[0-9]{10}$")
    role: str = Field(pattern=r"^(Agent|Buyer/Tenant|Owner)$")


class UserUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=2, max_length=150)
    middle_name: str | None = Field(default=None, max_length=150)
    last_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, pattern=r"^[0-9]{10}$")


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    middle_name: str | None
    last_name: str
    email: str
    phone: str
    role_id: int
    status: str


class UserRegistrationResponse(BaseModel):
    status: bool
    message: str
    user: UserResponse

class ChangeUserStatusRequest(BaseModel):
    status: UserStatus
    refresh_token: str