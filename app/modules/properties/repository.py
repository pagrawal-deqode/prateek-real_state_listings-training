from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.modules.properties.models import Property
from app.common.enums import ListingStatus, ListingType, UserStatus
from app.modules.users.models import User

def create_property(db: Session, data: dict):
    property_obj = Property(**data)
    db.add(property_obj)
    db.commit()
    db.refresh(property_obj)
    return property_obj


def get_property_by_id(db: Session, property_id: int):
    return db.scalar(
        select(Property).where(Property.id == property_id)
    )


def get_properties(db: Session, skip: int, limit: int, filters: dict):
    query = (
        select(Property)
        .join(User, Property.listed_by == User.id)
        .where(
            Property.status == ListingStatus.PUBLISHED,
            User.status == UserStatus.ACTIVE
        )
    )

    if filters.get("city"):
        query = query.where(Property.city.ilike(f"%{filters['city']}%"))

    if filters.get("state"):
        query = query.where(Property.state.ilike(f"%{filters['state']}%"))

    if filters.get("listing_type"):
        query = query.where(Property.listing_type == filters["listing_type"])

    if filters.get("property_category"):
        query = query.where(
            Property.property_category == filters["property_category"]
        )

    if filters.get("listing_type") == ListingType.SALE:
        price_column = Property.sale_price
    elif filters.get("listing_type") == ListingType.RENT:
        price_column = Property.rent_amount
    else:
        price_column = None

    if filters.get("min_price") is not None:
        if price_column is not None:
            query = query.where(price_column >= filters["min_price"])
        else:
            query = query.where(
                or_(
                    Property.sale_price >= filters["min_price"],
                    Property.rent_amount >= filters["min_price"]
                )
            )

    if filters.get("max_price") is not None:
        if price_column is not None:
            query = query.where(price_column <= filters["max_price"])
        else:
            query = query.where(
                or_(
                    Property.sale_price <= filters["max_price"],
                    Property.rent_amount <= filters["max_price"]
                )
            )

    if filters.get("bedrooms") is not None:
        query = query.where(Property.bedrooms >= filters["bedrooms"])

    query = query.order_by(Property.created_at.desc())
    query = query.offset(skip).limit(limit)

    return list(db.scalars(query).all())


def get_properties_by_owner(db: Session, owner_id: int, skip: int = 0, limit: int = 10):
    query = (
        select(Property)
        .where(Property.listed_by == owner_id)
        .order_by(Property.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(query).all())


def update_property(db: Session, property_obj: Property, changes: dict):
    for key, value in changes.items():
        setattr(property_obj, key, value)

    db.commit()
    db.refresh(property_obj)
    return property_obj


def get_pending_properties(db: Session, skip: int, limit: int):
    query = (
        select(Property)
        .where(Property.status == ListingStatus.PENDING)
        .order_by(Property.created_at.asc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(query).all())