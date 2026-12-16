from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import get_current_user
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse, UserUpdate
from app.modules.users import service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


@router.patch("/me", response_model=UserResponse)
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


@router.get("/{user_id}", response_model=UserResponse)
def get_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.id != user_id and current_user.role.title != "Admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=403,
            detail="You cannot access another user's profile"
        )

    return service.get_user(db, user_id)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user_by_id(
    user_id: int,
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.id != user_id:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=403,
            detail="You can only update your own profile"
        )

    return service.update_user(
        db,
        current_user,
        data.model_dump(exclude_unset=True)
    )
