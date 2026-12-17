from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.modules.inquiries.models import Inquiry
from app.modules.properties.models import Property


def create_inquiry(db: Session, data: dict):
    inquiry = Inquiry(**data)
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)
    return inquiry


def get_inquiry_by_id(db: Session, inquiry_id: int):
    return db.scalar(
        select(Inquiry)
        .options(joinedload(Inquiry.property))
        .where(Inquiry.id == inquiry_id)
    )


def get_received_inquiries(
    db: Session,
    owner_id: int,
    skip: int,
    limit: int
):
    query = (
        select(Inquiry)
        .join(Property, Inquiry.property_id == Property.id)
        .where(Property.listed_by == owner_id)
        .order_by(Inquiry.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(query).all())


def get_sent_inquiries(
    db: Session,
    sender_id: int,
    skip: int,
    limit: int
):
    query = (
        select(Inquiry)
        .where(Inquiry.sender_id == sender_id)
        .order_by(Inquiry.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(query).all())


def update_inquiry(db: Session, inquiry: Inquiry, changes: dict):
    for key, value in changes.items():
        setattr(inquiry, key, value)

    db.commit()
    db.refresh(inquiry)
    return inquiry