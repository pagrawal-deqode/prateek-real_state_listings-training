import json
import jwt

from dataclasses import dataclass
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from redis.exceptions import RedisError

from app.core.security import decode_token
from app.database.session import get_db
from app.modules.auth import repository as auth_repository
from app.modules.users.models import User
from app.common.enums import UserStatus
from app.integrations.redis_client import cache_redis
from app.core.config import settings


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login"
)


@dataclass
class CachedRole:
    title: str


@dataclass
class CachedCurrentUser:
    id: int
    first_name: str
    middle_name: str | None
    last_name: str
    email: str
    phone: str
    role_id: int
    status: UserStatus
    role: CachedRole


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> CachedCurrentUser:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    # --------------------------------------------------
    # 1. Decode and validate access token
    # --------------------------------------------------

    try:
        payload = decode_token(token)

        if payload.get("type") != "access":
            raise credentials_exception

        user_id = int(payload["sub"])
        token_id = payload["jti"]

    except (
        jwt.InvalidTokenError,
        ValueError,
        KeyError,
        TypeError
    ):
        raise credentials_exception

    # --------------------------------------------------
    # 2. Check whether the access token is revoked
    # --------------------------------------------------

    if auth_repository.is_token_revoked(db, token_id):
        raise credentials_exception

    # --------------------------------------------------
    # 3. Try to retrieve user details from Redis
    # --------------------------------------------------

    cache_key = f"cache:current-user:{user_id}"

    cached_user = None

    try:
        cached_user = cache_redis.get(cache_key)

    except RedisError:
        # Redis failure must not prevent authentication.
        cached_user = None

    user = None

    if cached_user:

        try:
            user_data = json.loads(cached_user)

            user = CachedCurrentUser(
                id=user_data["id"],
                first_name=user_data["first_name"],
                middle_name=user_data["middle_name"],
                last_name=user_data["last_name"],
                email=user_data["email"],
                phone=user_data["phone"],
                role_id=user_data["role_id"],
                status=UserStatus(user_data["status"]),
                role=CachedRole(
                    title=user_data["role_title"]
                )
            )

        except (
            ValueError,
            KeyError,
            TypeError,
            json.JSONDecodeError
        ):
            # Invalid or outdated cache entry.
            user = None

    # --------------------------------------------------
    # 4. If cache miss, retrieve complete user from DB
    # --------------------------------------------------

    if user is None:

        db_user = db.scalar(
            select(User)
            .options(joinedload(User.role))
            .where(User.id == user_id)
        )

        if not db_user:
            raise credentials_exception

        user = CachedCurrentUser(
            id=db_user.id,
            first_name=db_user.first_name,
            middle_name=db_user.middle_name,
            last_name=db_user.last_name,
            email=db_user.email,
            phone=db_user.phone,
            role_id=db_user.role_id,
            status=db_user.status,
            role=CachedRole(
                title=db_user.role.title
            )
        )

        # Prepare user details for Redis.
        user_data = {
            "id": user.id,
            "first_name": user.first_name,
            "middle_name": user.middle_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone": user.phone,
            "role_id": user.role_id,
            "status": user.status.value,
            "role_title": user.role.title
        }

        try:
            cache_redis.setex(
                cache_key,
                settings.CURRENT_USER_CACHE_TTL,
                json.dumps(user_data)
            )

        except RedisError:
            # Continue authentication using DB data.
            pass

    # --------------------------------------------------
    # 5. ALWAYS check current account status in PostgreSQL
    # --------------------------------------------------

    db_status = db.scalar(
        select(User.status).where(
            User.id == user_id
        )
    )

    if db_status is None:
        raise credentials_exception

    if db_status != UserStatus.ACTIVE:

        # Remove potentially outdated cached user details.
        try:
            cache_redis.delete(cache_key)
        except RedisError:
            pass

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not active"
        )

    # Keep the returned object's status consistent with PostgreSQL.
    user.status = db_status

    # --------------------------------------------------
    # 6. Return authenticated user
    # --------------------------------------------------

    return user


def require_roles(*allowed_roles: str):

    def role_checker(
        current_user: CachedCurrentUser = Depends(get_current_user)
    ):

        if current_user.role.title not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action"
            )

        return current_user

    return role_checker