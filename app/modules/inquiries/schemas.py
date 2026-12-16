from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from app.common.enums import InquiryStatus


class InquiryCreate(BaseModel):
    property_id: int = Field(gt=0)
    message: str | None = Field(default=None, min_length=5)


class InquiryStatusUpdate(BaseModel):
    status: InquiryStatus


class ScheduleVisitRequest(BaseModel):
    visit_scheduled_at: datetime


class InquiryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    property_id: int
    sender_id: int
    message: str
    status: InquiryStatus
    visit_scheduled_at: datetime | None