from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.common.enums import ListingStatus
from app.modules.properties import repository
from app.modules.properties.schemas import PropertyCreate


def get_property(db: Session, property_id: int):
    property_obj = repository.get_property_by_id(db, property_id)

    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")

    return property_obj


def create_property(db: Session, data, current_user):
    property_data = data.model_dump()

    property_data["listed_by"] = current_user.id
    property_data["status"] = ListingStatus.PENDING

    return repository.create_property(db, property_data)


def get_properties(db: Session, skip: int, limit: int, filters: dict):
    return repository.get_properties(db, skip, limit, filters)


def get_my_properties(db: Session, current_user, skip: int = 0, limit: int = 10):
    return repository.get_properties_by_owner(db, current_user.id, skip, limit)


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

    if property_obj.status in {
        ListingStatus.SUSPENDED,
        ListingStatus.SOLD,
        ListingStatus.RENTED
    }:
        raise HTTPException(
            status_code=400,
            detail="This property cannot be updated in its current status"
        )

    changes = data.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(status_code=400, detail="No update fields provided")

    # Validate the complete resulting property, not only the submitted fields.
    from app.modules.properties.schemas import PropertyCreate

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

    return repository.update_property(
        db,
        property_obj,
        validated_data.model_dump()
    )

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

    return repository.update_property(
        db,
        property_obj,
        {"status": new_status}
    )


def delete_property(db: Session, property_id: int):
    property_obj = get_property(db, property_id)

    try:
        repository.delete_property(db, property_obj)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Property cannot be deleted because related records exist"
        )


def get_pending_properties(db: Session, skip: int, limit: int):
    return repository.get_pending_properties(db, skip, limit)