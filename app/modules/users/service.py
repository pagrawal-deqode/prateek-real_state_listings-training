from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.users import repository


def get_user(db: Session, user_id: int):
    user = repository.get_user_by_id(db, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


def update_user(db: Session, user, changes: dict):
    changes = {
        key: value
        for key, value in changes.items()
        if value is not None
    }

    if not changes:
        raise HTTPException(
            status_code=400,
            detail="No update fields provided"
        )

    try:
        return repository.update_user(db, user, changes)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Phone number is already registered"
        )