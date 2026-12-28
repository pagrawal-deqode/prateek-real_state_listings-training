from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.modules.users.models import User
from app.modules.favorites.schemas import FavoriteResponse
from app.modules.favorites import service
from app.common.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/favorites", tags=["Favorites"])


@router.post("/add-favorite/{property_id}", response_model=FavoriteResponse, status_code=201)
def add_favorite(
    property_id: int,
    current_user: User = Depends(
        require_roles("Buyer/Tenant")
    ),
    db: Session = Depends(get_db)
):
    return service.add_favorite(db, property_id, current_user)


@router.delete("/remove-favorite/{property_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(
    property_id: int,
    current_user: User = Depends(
        require_roles("Buyer/Tenant")
    ),
    db: Session = Depends(get_db)
):
    service.remove_favorite(db, property_id, current_user)
    return None


@router.get("/get-user-favorites", response_model=list[FavoriteResponse])
def get_user_favorites(
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(
        require_roles("Buyer/Tenant")
    ),
    db: Session = Depends(get_db)
):
    return service.get_user_favorites(
        db,
        current_user,
        pagination.skip,
        pagination.limit
    )