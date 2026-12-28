import jwt
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.users import repository
from app.common.enums import UserStatus
from app.core.security import decode_token
from app.modules.auth import repository as auth_repository
from app.common.cache.cache_manager import invalidate_current_user_cache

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

    db_user = repository.get_user_by_id(db, user.id)

    if not db_user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    try:
        updated_user = repository.update_user(
            db,
            db_user,
            changes
        )

        invalidate_current_user_cache(updated_user.id)

        return updated_user

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Phone number is already registered"
        )

def change_user_status(
    db: Session,
    current_user,
    new_status: str,
    access_token: str,
    refresh_token: str
):
    """
    Allow a non-admin user to deactivate or delete
    their own account.
    """

    # 1. Admin accounts cannot use self-service status changes.
    if current_user.role.title == "Admin":
        raise HTTPException(
            status_code=403,
            detail="Admin accounts cannot change their status through this endpoint"
        )

    # 2. Only INACTIVE and DELETED are permitted.
    if new_status not in {
        UserStatus.INACTIVE.value,
        UserStatus.DELETED.value
    }:
        raise HTTPException(
            status_code=400,
            detail="You can only deactivate or delete your account"
        )

    # 3. Prevent changes to suspended accounts.
    if current_user.status == UserStatus.SUSPENDED:
        raise HTTPException(
            status_code=400,
            detail="Suspended accounts cannot change their status"
        )

    # 4. Prevent repeated status changes.
    if current_user.status == UserStatus.INACTIVE:
        raise HTTPException(
            status_code=400,
            detail="Account is already inactive"
        )

    if current_user.status == UserStatus.DELETED:
        raise HTTPException(
            status_code=400,
            detail="Your account is already deleted"
        )

    # 5. Decode and validate both tokens.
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

        access_user_id = int(access_payload["sub"])
        refresh_user_id = int(refresh_payload["sub"])

        if (
            access_user_id != current_user.id
            or refresh_user_id != current_user.id
        ):
            raise HTTPException(
                status_code=401,
                detail="Tokens do not belong to the authenticated user"
            )

        if access_payload["sub"] != refresh_payload["sub"]:
            raise HTTPException(
                status_code=401,
                detail="Access and refresh tokens belong to different users"
            )

        if auth_repository.is_token_revoked(
            db, access_payload["jti"]
        ):
            raise HTTPException(
                status_code=401,
                detail="Access token has already been revoked"
            )

        if auth_repository.is_token_revoked(
            db, refresh_payload["jti"]
        ):
            raise HTTPException(
                status_code=401,
                detail="Refresh token has already been revoked"
            )

    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token"
        )

    # 6. Prepare both tokens for revocation.
    revoked_tokens = [
        {
            "jti": access_payload["jti"],
            "user_id": current_user.id,
            "token_type": "access",
            "expires_at": datetime.fromtimestamp(
                access_payload["exp"],
                tz=timezone.utc
            )
        },
        {
            "jti": refresh_payload["jti"],
            "user_id": current_user.id,
            "token_type": "refresh",
            "expires_at": datetime.fromtimestamp(
                refresh_payload["exp"],
                tz=timezone.utc
            )
        }
    ]

    try:
        # 7. Revoke both tokens.
        auth_repository.add_revoked_tokens(
            db,
            revoked_tokens
        )

        db_user = repository.get_user_by_id(
            db,
            current_user.id
        )

        if not db_user:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        # 8. Update the account status and commit everything.
        updated_user = repository.change_user_status(
            db,
            db_user,
            UserStatus(new_status)
        )

        invalidate_current_user_cache(updated_user.id)

        return updated_user

    except Exception:
        db.rollback()
        raise