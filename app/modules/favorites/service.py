from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.common.enums import ListingStatus
from app.modules.favorites import repository
from app.modules.properties import repository as property_repository


def add_favorite(db: Session, property_id: int, current_user):
    property_obj = property_repository.get_property_by_id(db, property_id)

    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")

    if property_obj.status != ListingStatus.PUBLISHED:
        raise HTTPException(
            status_code=400,
            detail="Only published properties can be added to favorites"
        )

    if repository.get_favorite(db, current_user.id, property_id):
        raise HTTPException(
            status_code=409,
            detail="Property is already in favorites"
        )

    return repository.add_favorite(
        db, current_user.id, property_id
    )


def remove_favorite(db: Session, property_id: int, current_user):
    favorite = repository.get_favorite(db, current_user.id, property_id)

    if not favorite:
        raise HTTPException(status_code=404, detail="Favorite not found")

    repository.remove_favorite(db, favorite)


def get_user_favorites(
    db: Session,
    current_user,
    skip: int,
    limit: int
):
    return repository.get_user_favorites(
        db,
        current_user.id,
        skip,
        limit
    )