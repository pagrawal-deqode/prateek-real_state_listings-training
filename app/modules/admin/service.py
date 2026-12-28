from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.admin import repository
from app.common.enums import ListingStatus, UserStatus
from app.common.cache.cache_manager import (
    invalidate_my_properties_cache,
    invalidate_current_user_cache
)
from app.modules.favorites.service import (
    invalidate_property_favorite_caches, invalidate_owner_property_favorites
)
from app.common.notifications.email_notifications import queue_email
from app.modules.users import repository as user_repository

def get_users(db: Session, role: str | None, skip: int, limit: int):
    return repository.get_users(db, role, skip, limit)


def get_user_counts_by_role(db: Session):
    return repository.get_user_counts_by_role(db)


def get_property_count(db: Session):
    return {"total": repository.get_property_count(db)}


def get_reported_users(db: Session, skip: int, limit: int, role: str | None = None):
    return repository.get_reported_users(db, skip, limit, role)


def get_reported_properties(db: Session, skip: int, limit: int):
    return repository.get_reported_properties(db, skip, limit)


def suspend_user(db: Session, user_id: int, reason: str):
    user = repository.get_user(db, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.status == UserStatus.SUSPENDED:
        raise HTTPException(
            status_code=409,
            detail="User is already blocked"
        )

    if user.status == UserStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail="User is not approved and cannot be blocked"
        )

    updated_user = repository.suspend_user(
        db,
        user,
        reason
    )

    invalidate_current_user_cache(updated_user.id)
    invalidate_owner_property_favorites(db, updated_user.id)

    queue_email(
        recipient=updated_user.email,
        subject="Your Real Estate Listings account has been suspended",
        body=f"""
Hello {updated_user.first_name} {updated_user.last_name},

Your Real Estate Listings account has been suspended by the Admin.

Reason:
{reason}

Your account status is now SUSPENDED, and you can no longer
access protected features of the platform.

Please contact the support team if you believe this action
was taken in error.

Regards,
Real Estate Listings Team
"""
    )

    return updated_user


def suspend_property(db: Session, property_id: int, reason: str):
    property_obj = repository.get_property(db, property_id)

    if not property_obj:
        raise HTTPException(
            status_code=404,
            detail="Property not found"
        )

    not_allowed_status = {
        ListingStatus.SUSPENDED,
        ListingStatus.PENDING,
        ListingStatus.SOLD,
        ListingStatus.RENTED,
    }

    if property_obj.status in not_allowed_status:
        raise HTTPException(
            status_code=409,
            detail="Property cannot be suspended"
        )

    updated_property = repository.suspend_property(
        db,
        property_obj,
        reason
    )

    invalidate_my_properties_cache(updated_property.listed_by)
    invalidate_property_favorite_caches(db, updated_property.id)

    owner = user_repository.get_user_by_id(
        db,
        updated_property.listed_by
    )

    queue_email(
        recipient=owner.email,
        subject="Your property has been suspended",
        body=f"""
Hello {owner.first_name} {owner.last_name},

Your property has been suspended by the Admin.

Property details:
Property ID: {updated_property.id}
Title: {updated_property.title}
City: {updated_property.city}

Reason:
{reason}

Your property is no longer available as an active listing.

Please contact the support team if you need further information.

Regards,
Real Estate Listings Team
"""
    )

    return updated_property


def approve_property(db: Session, property_id: int):
    property_obj = repository.get_property(db, property_id)

    if not property_obj:
        raise HTTPException(
            status_code=404,
            detail="Property not found"
        )

    if property_obj.status != ListingStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail="Only pending properties can be approved"
        )

    updated_property = repository.approve_property(
        db,
        property_obj
    )

    invalidate_my_properties_cache(updated_property.listed_by)
    invalidate_property_favorite_caches(db, updated_property.id)

    owner = user_repository.get_user_by_id(
        db,
        updated_property.listed_by
    )

    queue_email(
        recipient=owner.email,
        subject="Your property has been approved",
        body=f"""
Hello {owner.first_name} {owner.last_name},

Your property has been approved by the Admin.

Property details:
Property ID: {updated_property.id}
Title: {updated_property.title}
City: {updated_property.city}
Status: {updated_property.status.value}

Your property is now published on Real Estate Listings.

Regards,
Real Estate Listings Team
"""
    )

    return updated_property


def get_pending_agents(db: Session, skip: int, limit: int):
    return repository.get_pending_agents(db, skip, limit)


def approve_agent(db: Session, user_id: int):
    user = repository.get_user(db, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    if user.role.title != "Agent":
        raise HTTPException(
            status_code=400,
            detail="User is not an Agent"
        )

    if user.status != UserStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail="Only pending Agents can be approved"
        )

    updated_user = repository.approve_agent(db, user)

    invalidate_current_user_cache(updated_user.id)

    queue_email(
        recipient=updated_user.email,
        subject="Your Agent account has been approved",
        body=f"""
Hello {updated_user.first_name} {updated_user.last_name},

Congratulations!

Your Agent account on Real Estate Listings has been approved
by the Admin.

You can now log in and start listing properties.

Regards,
Real Estate Listings Team
"""
    )

    return updated_user


def reject_property(db: Session, property_id: int):
    property_obj = repository.get_property(db, property_id)

    if not property_obj:
        raise HTTPException(
            status_code=404,
            detail="Property not found"
        )

    if property_obj.status != ListingStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail="Only pending properties can be rejected"
        )

    updated_property = repository.reject_property(
        db,
        property_obj
    )

    invalidate_my_properties_cache(updated_property.listed_by)
    invalidate_property_favorite_caches(db, updated_property.id)

    owner = user_repository.get_user_by_id(
        db,
        updated_property.listed_by
    )

    queue_email(
        recipient=owner.email,
        subject="Your property was not approved",
        body=f"""
Hello {owner.first_name} {owner.last_name},

Your property was reviewed by the Admin and was not approved.

Property details:
Property ID: {updated_property.id}
Title: {updated_property.title}
City: {updated_property.city}
Status: {updated_property.status.value}

Please review your property details and contact support
if you need further information.

Regards,
Real Estate Listings Team
"""
    )

    return updated_property


def reject_agent(db: Session, user_id: int):
    user = repository.get_user(db, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    if user.role.title != "Agent":
        raise HTTPException(
            status_code=400,
            detail="User is not an Agent"
        )

    if user.status != UserStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail="Only pending Agents can be rejected"
        )

    updated_user = repository.reject_agent(db, user)

    invalidate_current_user_cache(updated_user.id)

    queue_email(
        recipient=updated_user.email,
        subject="Your Agent application was not approved",
        body=f"""
Hello {updated_user.first_name} {updated_user.last_name},

Your application to register as an Agent on Real Estate Listings
has been reviewed by the Admin and was not approved.

Your account status is now REJECTED.

If you believe this decision was made in error, please contact
the Real Estate Listings support team.

Regards,
Real Estate Listings Team
"""
    )

    return updated_user