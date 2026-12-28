from fastapi import HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.common.enums import InquiryStatus, ListingStatus
from app.modules.inquiries import repository
from app.modules.properties import repository as property_repository
from app.modules.inquiries.schemas import InquiryResponse
from app.common.cache.cache_manager import (
    get_cache,
    set_cache,
    invalidate_inquiry_caches
)
from app.modules.users import repository as user_repository
from app.common.notifications.email_notifications import queue_email

def create_inquiry(db: Session, data, current_user):
    property_obj = property_repository.get_property_by_id(
        db,
        data.property_id
    )

    if not property_obj:
        raise HTTPException(
            status_code=404,
            detail="Property not found"
        )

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

    inquiry = repository.create_inquiry(
        db,
        {
            "property_id": data.property_id,
            "sender_id": current_user.id,
            "message": data.message,
            "status": InquiryStatus.NEW
        }
    )

    # Invalidate the Owner/Agent's received inquiries
    # and the Buyer's/Tenant's sent inquiries.
    invalidate_inquiry_caches(
        owner_id=property_obj.listed_by,
        sender_id=current_user.id
    )

    owner = user_repository.get_user_by_id(
        db,
        property_obj.listed_by
    )

    buyer_name = " ".join(
        part for part in [
            current_user.first_name,
            current_user.middle_name,
            current_user.last_name
        ]
        if part
    )

    queue_email(
        recipient=owner.email,
        subject=f"New inquiry for {property_obj.title}",
        body=f"""
Hello {owner.first_name} {owner.last_name},

You have received a new inquiry for your property.

Property details:
Property ID: {property_obj.id}
Title: {property_obj.title}
City: {property_obj.city}

Buyer/Tenant details:
Name: {buyer_name}
Email: {current_user.email}

Inquiry ID: {inquiry.id}

Message:
{inquiry.message}

Please log in to Real Estate Listings to review and respond
to this inquiry.

Regards,
Real Estate Listings Team
"""
    )

    return inquiry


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
    cache_key = (
        f"cache:received-inquiries:user:{current_user.id}:"
        f"skip:{skip}:limit:{limit}"
    )

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return cached_data

    inquiries = repository.get_received_inquiries(
        db,
        current_user.id,
        skip,
        limit
    )

    serialized_data = [
        InquiryResponse.model_validate(item).model_dump(mode="json")
        for item in inquiries
    ]

    set_cache(cache_key, serialized_data)

    return serialized_data


def get_sent_inquiries(
    db: Session,
    current_user,
    skip: int,
    limit: int
):
    cache_key = (
        f"cache:sent-inquiries:user:{current_user.id}:"
        f"skip:{skip}:limit:{limit}"
    )

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return cached_data

    inquiries = repository.get_sent_inquiries(
        db,
        current_user.id,
        skip,
        limit
    )

    serialized_data = [
        InquiryResponse.model_validate(item).model_dump(mode="json")
        for item in inquiries
    ]

    set_cache(cache_key, serialized_data)

    return serialized_data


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

    updated_inquiry = repository.update_inquiry(
        db,
        inquiry,
        {"status": new_status}
    )

    invalidate_inquiry_caches(
        owner_id=inquiry.property.listed_by,
        sender_id=inquiry.sender_id
    )

    buyer = user_repository.get_user_by_id(
        db,
        inquiry.sender_id
    )

    queue_email(
        recipient=buyer.email,
        subject=f"Your inquiry status has changed - {inquiry.property.title}",
        body=f"""
    Hello {buyer.first_name} {buyer.last_name},

    The status of your inquiry has been updated.

    Inquiry details:
    Inquiry ID: {updated_inquiry.id}
    Property: {inquiry.property.title}
    New Status: {updated_inquiry.status.value}

    Please log in to Real Estate Listings to view the latest
    details of your inquiry.

    Regards,
    Real Estate Listings Team
    """
    )

    return updated_inquiry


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

    updated_inquiry = repository.update_inquiry(
        db,
        inquiry,
        {
            "status": InquiryStatus.VISIT_SCHEDULED,
            "visit_scheduled_at": visit_at
        }
    )

    invalidate_inquiry_caches(
        owner_id=inquiry.property.listed_by,
        sender_id=inquiry.sender_id
    )

    buyer = user_repository.get_user_by_id(
        db,
        inquiry.sender_id
    )

    queue_email(
        recipient=buyer.email,
        subject=f"Property visit scheduled - {inquiry.property.title}",
        body=f"""
    Hello {buyer.first_name} {buyer.last_name},

    A visit has been scheduled for the property you enquired about.

    Property details:
    Property ID: {inquiry.property.id}
    Title: {inquiry.property.title}
    City: {inquiry.property.city}

    Visit details:
    Inquiry ID: {updated_inquiry.id}
    Scheduled Date and Time: {visit_at.isoformat()}

    Please log in to Real Estate Listings to view your inquiry.

    Regards,
    Real Estate Listings Team
    """
    )

    return updated_inquiry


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

    updated_inquiry = repository.update_inquiry(
        db,
        inquiry,
        {
            "status": InquiryStatus.WITHDRAWN,
            "visit_scheduled_at": None
        }
    )

    invalidate_inquiry_caches(
        owner_id=inquiry.property.listed_by,
        sender_id=inquiry.sender_id
    )

    return updated_inquiry