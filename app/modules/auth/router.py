from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import oauth2_scheme
from app.modules.auth.schemas import (
    RegisterRequest,
    RegistrationResponse,
    TokenResponse,
    RefreshRequest,
    LogoutRequest
)
from app.modules.auth import service
from app.common.rate_limit import enforce_login_rate_limit


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):
    user = service.register_user(db, data)

    return {
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "role": user.role.title,
        "status": user.status
    }


@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    # OAuth2PasswordRequestForm uses the field named "username".
    # In this project, the username value is the user's email.

    enforce_login_rate_limit(request)
    
    return service.login_user(
        db,
        form_data.username,
        form_data.password
    )


@router.post("/refresh-token", response_model=TokenResponse)
def refresh(
    data: RefreshRequest,
    db: Session = Depends(get_db)
):
    return service.refresh_access_token(
        db,
        data.refresh_token
    )


@router.post("/logout")
def logout(
    data: LogoutRequest,
    access_token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    return service.logout_user(
        db,
        access_token,
        data.refresh_token
    )