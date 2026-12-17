from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.common.enums import InquiryStatus, ListingStatus
from app.modules.inquiries import repository
from app.modules.properties import repository as property_repository


def create_inquiry(db: Session, data, current_user):
    property_obj = property_repository.get_property_by_id(
        db, data.property_id
    )

    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")

    if property_obj.status != ListingStatus.PUBLISHED:
        raise HTTPException(
            status_code=400,
            detail="Inquiry can only be sent for a published property"
        )

    if property_obj.listed_by == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot send an inquiry for your own property"
        )

    return repository.create_inquiry(
        db,
        {
            "property_id": data.property_id,
            "sender_id": current_user.id,
            "message": data.message,
            "status": InquiryStatus.NEW
        }
    )


def get_inquiry(db: Session, inquiry_id: int, current_user):
    inquiry = repository.get_inquiry_by_id(db, inquiry_id)

    if not inquiry:
        raise HTTPException(status_code=404, detail="Inquiry not found")

    is_sender = inquiry.sender_id == current_user.id
    is_property_owner = inquiry.property.listed_by == current_user.id
    is_admin = current_user.role.title == "Admin"

    if not (is_sender or is_property_owner or is_admin):
        raise HTTPException(
            status_code=403,
            detail="You cannot access this inquiry"
        )

    return inquiry


def get_received_inquiries(
    db: Session,
    current_user,
    skip: int,
    limit: int
):
    return repository.get_received_inquiries(
        db,
        current_user.id,
        skip,
        limit
    )


def get_sent_inquiries(
    db: Session,
    current_user,
    skip: int,
    limit: int
):
    return repository.get_sent_inquiries(
        db,
        current_user.id,
        skip,
        limit
    )


def update_inquiry_status(
    db: Session,
    inquiry_id: int,
    current_user,
    new_status: InquiryStatus
):
    inquiry = repository.get_inquiry_by_id(db, inquiry_id)

    if not inquiry:
        raise HTTPException(status_code=404, detail="Inquiry not found")

    if inquiry.property.listed_by != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot update inquiries for another user's property"
        )

    allowed_statuses = {
        InquiryStatus.CONTACTED,
        InquiryStatus.REJECTED,
        InquiryStatus.CLOSED
    }

    if new_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Use the schedule-visit endpoint for VISIT_SCHEDULED"
        )

    if inquiry.status in {
        InquiryStatus.REJECTED,
        InquiryStatus.CLOSED,
        InquiryStatus.WITHDRAWN
    }:
        raise HTTPException(
            status_code=400,
            detail="This inquiry is already in a final status"
        )

    return repository.update_inquiry(
        db, inquiry, {"status": new_status}
    )


def schedule_visit(db: Session, inquiry_id: int, current_user, visit_at):
    inquiry = repository.get_inquiry_by_id(db, inquiry_id)

    if not inquiry:
        raise HTTPException(status_code=404, detail="Inquiry not found")

    if inquiry.property.listed_by != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot schedule visits for another user's property"
        )

    if inquiry.status in {
        InquiryStatus.REJECTED,
        InquiryStatus.CLOSED,
        InquiryStatus.WITHDRAWN
    }:
        raise HTTPException(
            status_code=400,
            detail="Cannot schedule a visit for a closed inquiry"
        )

    from datetime import datetime, timezone

    if visit_at.tzinfo is None:
        raise HTTPException(
            status_code=422,
            detail="Visit date/time must include a timezone"
        )

    if visit_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=400,
            detail="Visit time must be in the future"
        )

    return repository.update_inquiry(
        db,
        inquiry,
        {
            "status": InquiryStatus.VISIT_SCHEDULED,
            "visit_scheduled_at": visit_at
        }
    )


def withdraw_inquiry(db: Session, inquiry_id: int, current_user):
    inquiry = repository.get_inquiry_by_id(db, inquiry_id)

    if not inquiry:
        raise HTTPException(status_code=404, detail="Inquiry not found")

    if inquiry.sender_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only withdraw your own inquiry"
        )

    if inquiry.status in {
        InquiryStatus.REJECTED,
        InquiryStatus.CLOSED,
        InquiryStatus.WITHDRAWN
    }:
        raise HTTPException(
            status_code=400,
            detail="This inquiry cannot be withdrawn"
        )

    return repository.update_inquiry(
        db,
        inquiry,
        {
            "status": InquiryStatus.WITHDRAWN,
            "visit_scheduled_at": None
        }
    )