from pydantic import BaseModel, ConfigDict, Field


class SuspendRequest(BaseModel):
    reason: str = Field(min_length=5)


class CountResponse(BaseModel):
    total: int


class RoleCountResponse(BaseModel):
    role: str
    count: int


class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: str
    phone: str
    role_id: int
    status: str