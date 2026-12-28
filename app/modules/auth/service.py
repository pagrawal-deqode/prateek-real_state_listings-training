from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
import jwt
from datetime import datetime, timezone

from app.common.enums import UserStatus
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token
)
from app.modules.auth import repository
from app.modules.users import repository as user_repository
from app.modules.roles.models import Role
from app.common.notifications.email_notifications import queue_email

ALLOWED_REGISTRATION_ROLES = {
    "Agent",
    "Owner",
    "Buyer/Tenant"
}


def register_user(db: Session, data):
    if data.role not in ALLOWED_REGISTRATION_ROLES:
        raise HTTPException(
            status_code=400,
            detail="Invalid registration role"
        )

    if user_repository.get_user_by_email(db, data.email):
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    if user_repository.get_user_by_phone(db, data.phone):
        raise HTTPException(
            status_code=409,
            detail="Phone is already registered with another account"
        )

    role = db.query(Role).filter(
        Role.title == data.role
    ).first()

    if not role:
        raise HTTPException(
            status_code=400,
            detail="Role is not configured in the database"
        )

    # Agents require admin approval.
    account_status = (
        UserStatus.PENDING
        if data.role == "Agent"
        else UserStatus.ACTIVE
    )

    user_data = {
        "first_name": data.first_name,
        "middle_name": data.middle_name,
        "last_name": data.last_name,
        "email": data.email,
        "phone": data.phone,
        "password_hash": hash_password(data.password),
        "role_id": role.id,
        "status": account_status
    }

    try:
        user = user_repository.create_user(db, user_data)

        full_name = " ".join(
            part for part in [
                user.first_name,
                user.middle_name,
                user.last_name
            ]
            if part
        )

        queue_email(
            recipient=user.email,
            subject="Welcome to Real Estate Listings",
            body=f"""
        Hello {full_name},

        Your registration on Real Estate Listings was successful.

        Account details:
        Name: {full_name}
        Email: {user.email}
        Role: {user.role.title}
        Account Status: {user.status.value}

        {"Your Agent account is pending Admin approval. You will receive another email once it has been reviewed." if user.role.title == "Agent" else "You can now log in and use your account."}

        Thank you for joining Real Estate Listings.

        Regards,
        Real Estate Listings Team
        """
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email or phone number is already registered"
        )

    return user


def login_user(db: Session, email: str, password: str):
    user = user_repository.get_user_by_email(db, email)

    if not user or not verify_password(
        password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not active"
        )

    access_token, _, _ = create_access_token(user.id)
    refresh_token, _, _ = create_refresh_token(user.id)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


def refresh_access_token(db: Session, refresh_token: str):
    invalid_exception = HTTPException(
        status_code=401,
        detail="Invalid or expired refresh token"
    )

    try:
        payload = decode_token(refresh_token)

        if payload.get("type") != "refresh":
            raise invalid_exception

        user_id = int(payload["sub"])
        token_id = payload["jti"]

        if repository.is_token_revoked(db, token_id):
            raise invalid_exception

    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise invalid_exception

    user = user_repository.get_user_by_id(db, user_id)

    if not user or user.status != UserStatus.ACTIVE:
        raise invalid_exception

    # Revoke the old refresh token to prevent reuse.
    expires_at = datetime.fromtimestamp(
        payload["exp"],
        tz=timezone.utc
    )

    repository.revoke_token(
        db,
        token_id,
        user_id,
        "refresh",
        expires_at
    )

    access_token, _, _ = create_access_token(user_id)
    new_refresh_token, _, _ = create_refresh_token(user_id)

    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }


def logout_user(
    db: Session,
    access_token: str,
    refresh_token: str
):
    try:
        access_payload = decode_token(access_token)
        refresh_payload = decode_token(refresh_token)

        if access_payload.get("type") != "access":
            raise HTTPException(
                status_code=401,
                detail="Invalid access token"
            )

        if refresh_payload.get("type") != "refresh":
            raise HTTPException(
                status_code=401,
                detail="Invalid refresh token"
            )

        if access_payload["sub"] != refresh_payload["sub"]:
            raise HTTPException(
                status_code=401,
                detail="Tokens belong to different users"
            )

        access_id = access_payload["jti"]
        refresh_id = refresh_payload["jti"]

        if repository.is_token_revoked(db, access_id):
            raise HTTPException(
                status_code=401,
                detail="Access token already revoked"
            )

        if repository.is_token_revoked(db, refresh_id):
            raise HTTPException(
                status_code=401,
                detail="Refresh token already revoked"
            )

        user_id = int(access_payload["sub"])

        access_expiry = datetime.fromtimestamp(
            access_payload["exp"],
            tz=timezone.utc
        )

        refresh_expiry = datetime.fromtimestamp(
            refresh_payload["exp"],
            tz=timezone.utc
        )

        repository.revoke_token(
            db,
            access_id,
            user_id,
            "access",
            access_expiry
        )

        repository.revoke_token(
            db,
            refresh_id,
            user_id,
            "refresh",
            refresh_expiry
        )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    return {
        "message": "Successfully logged out"
    }