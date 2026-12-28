from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import get_current_user, oauth2_scheme
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse, UserUpdate, ChangeUserStatusRequest
from app.modules.users import service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/get-my-profile", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


@router.patch("/update-my-profile", response_model=UserResponse)
def update_my_profile(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return service.update_user(
        db,
        current_user,
        data.model_dump(exclude_unset=True)
    )


@router.get("/get-user-by-id/{user_id}", response_model=UserResponse)
def get_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return service.get_user(db, user_id)


@router.patch(
    "/change-my-status",
    response_model=UserResponse
)
def change_my_account_status(
    data: ChangeUserStatusRequest,
    current_user: User = Depends(get_current_user),
    access_token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    return service.change_user_status(
        db=db,
        current_user=current_user,
        new_status=data.status,
        access_token=access_token,
        refresh_token=data.refresh_token
    )