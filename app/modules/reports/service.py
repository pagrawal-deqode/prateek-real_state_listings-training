from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.reports import repository
from app.modules.users import repository as user_repository
from app.modules.properties import repository as property_repository


def report_user(
    db: Session,
    target_user_id: int,
    current_user,
    reason: str
):
    target = user_repository.get_user_by_id(db, target_user_id)

    if not target:
        raise HTTPException(
            status_code=404,
            detail="Reported user not found"
        )

    if target.id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot report yourself"
        )

    target_role = target.role.title
    reporter_role = current_user.role.title

    allowed = (
        reporter_role == "Buyer/Tenant"
        and target_role in {"Agent", "Owner"}
    ) or (
        reporter_role in {"Agent", "Owner"}
        and target_role == "Buyer/Tenant"
    )

    if not allowed:
        raise HTTPException(
            status_code=400,
            detail="This user-reporting combination is not allowed"
        )

    return repository.create_user_report(
        db,
        {
            "user_id": target_user_id,
            "reporter_id": current_user.id,
            "reason": reason
        }
    )


def report_property(
    db: Session,
    property_id: int,
    current_user,
    reason: str
):
    property_obj = property_repository.get_property_by_id(
        db, property_id
    )

    if not property_obj:
        raise HTTPException(
            status_code=404,
            detail="Property not found"
        )

    if property_obj.listed_by == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot report your own property"
        )

    return repository.create_property_report(
        db,
        {
            "property_id": property_id,
            "reporter_id": current_user.id,
            "reason": reason
        }
    )


def get_reported_users(db: Session, skip: int, limit: int):
    return repository.get_reported_users(db, skip, limit)


def get_reported_properties(db: Session, skip: int, limit: int):
    return repository.get_reported_properties(db, skip, limit)