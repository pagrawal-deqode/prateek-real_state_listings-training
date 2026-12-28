from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.modules.users.models import User
from app.modules.roles.models import Role
from app.modules.properties.models import Property
from app.modules.reports.models import (
    ReportedUser,
    ReportedListing,
    BlockedUser,
    BlockedListing
)
from app.common.enums import UserStatus, ListingStatus


def get_users(db: Session, role_title: str | None, skip: int, limit: int):
    query = select(User).join(User.role)

    if role_title:
        query = query.where(Role.title == role_title)

    query = query.order_by(User.created_at.desc()).offset(skip).limit(limit)
    return list(db.scalars(query).all())


def get_user_counts_by_role(db: Session):
    query = (
        select(Role.title, func.count(User.id))
        .outerjoin(User, User.role_id == Role.id)
        .group_by(Role.id, Role.title)
        .order_by(Role.title)
    )
    return [
        {"role": role, "count": count}
        for role, count in db.execute(query).all()
    ]


def get_property_count(db: Session):
    return db.scalar(select(func.count(Property.id))) or 0


def get_reported_users(
    db: Session,
    skip: int,
    limit: int,
    role_title: str | None = None
):
    query = (
        select(ReportedUser)
        .join(ReportedUser.reported_user)
        .join(User.role)
    )

    if role_title:
        query = query.where(Role.title == role_title)

    query = (
        query
        .order_by(ReportedUser.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(query).all())


def get_reported_properties(db: Session, skip: int, limit: int):
    query = (
        select(ReportedListing)
        .order_by(ReportedListing.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(query).all())


def get_user(db: Session, user_id: int):
    return db.scalar(select(User).where(User.id == user_id))


def get_property(db: Session, property_id: int):
    return db.scalar(select(Property).where(Property.id == property_id))


def get_blocked_user(db: Session, user_id: int):
    return db.scalar(
        select(BlockedUser).where(BlockedUser.user_id == user_id)
    )


def get_blocked_listing(db: Session, property_id: int):
    return db.scalar(
        select(BlockedListing).where(
            BlockedListing.property_id == property_id
        )
    )


def suspend_user(db: Session, user: User, reason: str):
    user.status = UserStatus.SUSPENDED

    if not get_blocked_user(db, user.id):
        db.add(BlockedUser(user_id=user.id, reason=reason))

    db.commit()
    db.refresh(user)
    return user


def suspend_property(db: Session, property_obj: Property, reason: str):
    property_obj.status = ListingStatus.SUSPENDED

    if not get_blocked_listing(db, property_obj.id):
        db.add(BlockedListing(property_id=property_obj.id, reason=reason))

    db.commit()
    db.refresh(property_obj)
    return property_obj


def approve_property(db: Session, property_obj: Property):
    property_obj.status = ListingStatus.PUBLISHED
    db.commit()
    db.refresh(property_obj)
    return property_obj


def get_pending_agents(db: Session, skip: int, limit: int):
    query = (
        select(User)
        .join(User.role)
        .where(
            Role.title == "Agent",
            User.status == UserStatus.PENDING
        )
        .order_by(User.created_at.asc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(query).all())


def approve_agent(db: Session, user: User):
    user.status = UserStatus.ACTIVE
    db.commit()
    db.refresh(user)
    return user

def reject_property(db: Session, property: Property):
    property.status = ListingStatus.REJECTED

    db.commit()
    db.refresh(property)

    return property

def reject_agent(db: Session, user: User):
    user.status = UserStatus.REJECTED

    db.commit()
    db.refresh(user)

    return user