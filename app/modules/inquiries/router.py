from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import get_current_user, require_roles
from app.modules.users.models import User
from app.modules.inquiries.schemas import (
    InquiryCreate,
    InquiryResponse,
    InquiryStatusUpdate,
    ScheduleVisitRequest
)
from app.modules.inquiries import service
from app.common.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/inquiries", tags=["Inquiries"])


@router.post("/send-inquiry", response_model=InquiryResponse, status_code=201)
def send_inquiry(
    data: InquiryCreate,
    current_user: User = Depends(
        require_roles("Buyer/Tenant")
    ),
    db: Session = Depends(get_db)
):
    return service.create_inquiry(db, data, current_user)


@router.get("/get-received-inquiries", response_model=list[InquiryResponse])
def get_received_inquiries(
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(
        require_roles("Owner", "Agent")
    ),
    db: Session = Depends(get_db)
):
    return service.get_received_inquiries(
        db,
        current_user,
        pagination.skip,
        pagination.limit
    )


@router.get("/get-sent-inquiries", response_model=list[InquiryResponse])
def get_sent_inquiries(
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(
        require_roles("Buyer/Tenant")
    ),
    db: Session = Depends(get_db)
):
    return service.get_sent_inquiries(
        db,
        current_user,
        pagination.skip,
        pagination.limit
    )


@router.get("/get-inquiry/{inquiry_id}", response_model=InquiryResponse)
def get_inquiry(
    inquiry_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return service.get_inquiry(db, inquiry_id, current_user)


@router.patch("/update-inquiry-status/{inquiry_id}", response_model=InquiryResponse)
def update_inquiry_status(
    inquiry_id: int,
    data: InquiryStatusUpdate,
    current_user: User = Depends(
        require_roles("Owner", "Agent")
    ),
    db: Session = Depends(get_db)
):
    return service.update_inquiry_status(
        db, inquiry_id, current_user, data.status
    )


@router.patch(
    "/schedule-visit/{inquiry_id}",
    response_model=InquiryResponse
)
def schedule_visit(
    inquiry_id: int,
    data: ScheduleVisitRequest,
    current_user: User = Depends(
        require_roles("Owner", "Agent")
    ),
    db: Session = Depends(get_db)
):
    return service.schedule_visit(
        db,
        inquiry_id,
        current_user,
        data.visit_scheduled_at
    )


@router.patch("/withdraw-inquiry/{inquiry_id}", response_model=InquiryResponse)
def withdraw_inquiry(
    inquiry_id: int,
    current_user: User = Depends(
        require_roles("Buyer/Tenant")
    ),
    db: Session = Depends(get_db)
):
    return service.withdraw_inquiry(
        db, inquiry_id, current_user
    )