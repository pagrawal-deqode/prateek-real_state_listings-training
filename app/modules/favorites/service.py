from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.common.enums import ListingStatus
from app.modules.favorites import repository
from app.modules.properties import repository as property_repository
from app.modules.favorites.schemas import FavoriteResponse
from app.common.cache.cache_manager import (
    get_cache, 
    set_cache, 
    invalidate_favorites_cache
)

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

    favorite = repository.add_favorite(
        db,
        current_user.id,
        property_id
    )

    invalidate_favorites_cache(current_user.id)

    return favorite


def remove_favorite(db: Session, property_id: int, current_user):
    favorite = repository.get_favorite(
        db,
        current_user.id,
        property_id
    )

    if not favorite:
        raise HTTPException(
            status_code=404,
            detail="Favorite not found"
        )

    repository.remove_favorite(db, favorite)

    invalidate_favorites_cache(current_user.id)


def get_user_favorites(
    db: Session,
    current_user,
    skip: int,
    limit: int
):
    cache_key = (
        f"cache:favorites:user:{current_user.id}:"
        f"skip:{skip}:limit:{limit}"
    )

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return cached_data

    favorites = repository.get_user_favorites(
        db,
        current_user.id,
        skip,
        limit
    )

    serialized_data = [
        FavoriteResponse.model_validate(item).model_dump(mode="json")
        for item in favorites
    ]

    set_cache(cache_key, serialized_data)

    return serialized_data


def invalidate_property_favorite_caches(db: Session, property_id: int):
    user_ids = repository.get_user_ids_for_property(
        db,
        property_id
    )

    for user_id in user_ids:
        invalidate_favorites_cache(user_id)


def invalidate_owner_property_favorites(db: Session, owner_id: int):
    user_ids = repository.get_user_ids_for_owner_properties(
        db,
        owner_id
    )

    for user_id in user_ids:
        invalidate_favorites_cache(user_id)