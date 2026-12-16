import hashlib
import secrets

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.common.enums import UserStatus
from app.modules.users import repository


def hash_password(password: str) -> str:
    """
    Temporary password hashing for registration.
    """
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        310000
    ).hex()

    return f"pbkdf2_sha256$310000${salt}${hashed}"


def register_user(db: Session, data):
    if repository.get_user_by_email(db, data.email):
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    if repository.get_user_by_phone(db, data.phone):
        raise HTTPException(
            status_code=409,
            detail="Phone number already registered"
        )

    role = repository.get_role_by_title(db, data.role)

    if not role:
        raise HTTPException(
            status_code=400,
            detail=f"Role '{data.role}' does not exist. Seed roles first."
        )

    user_status = (
        UserStatus.PENDING
        if data.role == "Agent"
        else UserStatus.ACTIVE
    )

    user_data = data.model_dump(exclude={"password", "role"})
    user_data["password_hash"] = hash_password(data.password)
    user_data["role_id"] = role.id
    user_data["status"] = user_status

    try:
        return repository.create_user(db, user_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email or phone number already exists"
        )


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