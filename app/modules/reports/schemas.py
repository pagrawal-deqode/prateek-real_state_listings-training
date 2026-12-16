from pydantic import BaseModel, ConfigDict, Field


class ReportUserCreate(BaseModel):
    reason: str | None = Field(default=None, min_length=5)


class ReportPropertyCreate(BaseModel):
    reason: str | None = Field(default=None, min_length=5)


class ReportedUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    reporter_id: int
    reason: str


class ReportedListingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    property_id: int
    reporter_id: int
    reason: str