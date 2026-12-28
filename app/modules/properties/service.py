from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.common.enums import ListingStatus
from app.modules.properties import repository
from app.modules.properties.schemas import PropertyCreate, PropertyResponse
from app.common.cache.cache_manager import (
    get_cache,
    set_cache,
    invalidate_my_properties_cache
)
from app.modules.favorites.service import (
    invalidate_property_favorite_caches
)
from app.common.notifications.email_notifications import queue_email

def get_property(db: Session, property_id: int):

    property_obj = repository.get_property_by_id(
        db,
        property_id
    )

    if not property_obj:
        raise HTTPException(
            status_code=404,
            detail="Property not found"
        )

    return property_obj


def create_property(db: Session, data, current_user):
    property_data = data.model_dump()

    property_data["listed_by"] = current_user.id
    property_data["status"] = ListingStatus.PENDING

    property_obj = repository.create_property(
        db,
        property_data
    )

    invalidate_my_properties_cache(current_user.id)

    full_name = " ".join(
        part for part in [
            current_user.first_name,
            current_user.middle_name,
            current_user.last_name
        ]
        if part
    )

    queue_email(
        recipient=current_user.email,
        subject="Property submitted successfully",
        body=f"""
Hello {full_name},

Your property has been submitted successfully.

Property details:
Property ID: {property_obj.id}
Title: {property_obj.title}
City: {property_obj.city}
Listing Type: {property_obj.listing_type.value}
Status: {property_obj.status.value}

Your property is pending Admin review. We will notify you
when the review is complete.

Regards,
Real Estate Listings Team
"""
    )

    return property_obj


def get_properties(db: Session, skip: int, limit: int, filters: dict):
    return repository.get_properties(db, skip, limit, filters)


def get_my_properties(
    db: Session,
    current_user,
    skip: int = 0,
    limit: int = 10
):
    cache_key = (
        f"cache:my-properties:user:{current_user.id}:"
        f"skip:{skip}:limit:{limit}"
    )

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return cached_data

    properties = repository.get_properties_by_owner(
        db,
        current_user.id,
        skip,
        limit
    )

    serialized_data = [
        PropertyResponse.model_validate(item).model_dump(mode="json")
        for item in properties
    ]

    set_cache(cache_key, serialized_data)

    return serialized_data


def update_property(
    db: Session,
    property_id: int,
    data,
    current_user
):
    property_obj = repository.get_property_by_id(db, property_id)

    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")

    if (
        property_obj.listed_by != current_user.id
        and current_user.role.title != "Admin"
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot update another user's property"
        )

    if property_obj.status not in {
        ListingStatus.PENDING,
        ListingStatus.PUBLISHED
    }:
        raise HTTPException(
            status_code=400,
            detail="This property cannot be updated in its current status"
        )

    changes = data.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(status_code=400, detail="No update fields provided")

    nullable_fields = {"description"}

    for field, value in changes.items():
        if value is None and field not in nullable_fields:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null")

    # Validate the complete resulting property, not only the submitted fields.
    current_data = {
        column.name: getattr(property_obj, column.name)
        for column in property_obj.__table__.columns
        if column.name not in {"id", "created_at", "updated_at", "status"}
    }

    current_data.update(changes)

    validated_data = PropertyCreate.model_validate(
        {
            key: value
            for key, value in current_data.items()
            if key != "listed_by"
        }
    )

    updated_property = repository.update_property(
        db,
        property_obj,
        validated_data.model_dump()
    )

    invalidate_my_properties_cache(updated_property.listed_by)
    invalidate_property_favorite_caches(db, updated_property.id)

    return updated_property


def update_property_status(
    db: Session,
    property_id: int,
    new_status: ListingStatus,
    current_user
):
    property_obj = repository.get_property_by_id(db, property_id)

    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")

    if property_obj.listed_by != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot update another user's property"
        )

    allowed_statuses = {
        ListingStatus.WITHDRAWN,
        ListingStatus.UNDER_OFFER,
        ListingStatus.SOLD,
        ListingStatus.RENTED
    }

    if new_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="This status cannot be set by an Owner or Agent"
        )

    if property_obj.status != ListingStatus.PUBLISHED and new_status != ListingStatus.WITHDRAWN:
        raise HTTPException(
            status_code=400,
            detail="Only published properties can transition to this status"
        )

    updated_property = repository.update_property(
        db,
        property_obj,
        {"status": new_status}
    )

    invalidate_my_properties_cache(property_obj.listed_by)
    invalidate_property_favorite_caches(db, property_obj.id)

    return updated_property


def get_pending_properties(db: Session, skip: int, limit: int):
    return repository.get_pending_properties(db, skip, limit)