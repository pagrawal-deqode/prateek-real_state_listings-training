from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.reports.models import ReportedUser, ReportedListing


def create_user_report(db: Session, data: dict):
    report = ReportedUser(**data)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def create_property_report(db: Session, data: dict):
    report = ReportedListing(**data)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def get_reported_users(db: Session, skip: int, limit: int):
    query = (
        select(ReportedUser)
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