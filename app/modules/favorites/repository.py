from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.modules.favorites.models import Favorite
from app.modules.properties.models import Property


def get_favorite(db: Session, user_id: int, property_id: int):
    return db.scalar(
        select(Favorite).where(
            Favorite.user_id == user_id,
            Favorite.property_id == property_id
        )
    )


def add_favorite(db: Session, user_id: int, property_id: int):
    favorite = Favorite(user_id=user_id, property_id=property_id)
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    return favorite


def remove_favorite(db: Session, favorite: Favorite):
    db.delete(favorite)
    db.commit()


def get_user_favorites(
    db: Session,
    user_id: int,
    skip: int,
    limit: int
):
    query = (
        select(Favorite)
        .options(joinedload(Favorite.property))
        .where(Favorite.user_id == user_id)
        .order_by(Favorite.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(query).all())


def get_user_ids_for_property(db: Session, property_id: int):
    return list(
        db.scalars(
            select(Favorite.user_id).where(
                Favorite.property_id == property_id
            )
        ).all()
    )


def get_user_ids_for_owner_properties(db: Session, owner_id: int):
    return list(
        db.scalars(
            select(Favorite.user_id)
            .join(Property, Favorite.property_id == Property.id)
            .where(Property.listed_by == owner_id)
            .distinct()
        ).all()
    )