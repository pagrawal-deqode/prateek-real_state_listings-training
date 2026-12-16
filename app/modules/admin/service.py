from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.admin import repository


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
        raise HTTPException(status_code=404, detail="User not found")

    if user.status.value == "SUSPENDED":
        raise HTTPException(status_code=409, detail="User is already suspended")

    return repository.suspend_user(db, user, reason)


def suspend_property(db: Session, property_id: int, reason: str):
    property_obj = repository.get_property(db, property_id)

    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")

    if property_obj.status.value == "SUSPENDED":
        raise HTTPException(
            status_code=409,
            detail="Property is already suspended"
        )

    return repository.suspend_property(db, property_obj, reason)


def approve_property(db: Session, property_id: int):
    property_obj = repository.get_property(db, property_id)

    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")

    if property_obj.status.value != "PENDING":
        raise HTTPException(
            status_code=400,
            detail="Only pending properties can be approved"
        )

    return repository.approve_property(db, property_obj)


def get_pending_agents(db: Session, skip: int, limit: int):
    return repository.get_pending_agents(db, skip, limit)


def approve_agent(db: Session, user_id: int):
    user = repository.get_user(db, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="Agent not found")

    if user.role.title != "Agent":
        raise HTTPException(status_code=400, detail="User is not an Agent")

    if user.status.value != "PENDING":
        raise HTTPException(
            status_code=400,
            detail="Only pending Agents can be approved"
        )

    return repository.approve_agent(db, user)