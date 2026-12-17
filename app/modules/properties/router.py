from decimal import Decimal
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.common.pagination import PaginationParams, get_pagination
from app.common.enums import ListingType, PropertyCategory
from app.modules.properties.schemas import (
    PropertyCreate,
    PropertyUpdate,
    PropertyStatusUpdate,
    PropertyResponse
)
from app.modules.properties import service
from app.modules.users.models import User

router = APIRouter(prefix="/properties", tags=["Properties"])


@router.post(
    "",
    response_model=PropertyResponse,
    status_code=201
)
def create_property(
    data: PropertyCreate,
    current_user: User = Depends(
        require_roles("Owner", "Agent")
    ),
    db: Session = Depends(get_db)
):
    return service.create_property(db, data, current_user)


@router.get(
    "/my-listings",
    response_model=list[PropertyResponse]
)
def get_my_listings(
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(
        require_roles("Owner", "Agent")
    ),
    db: Session = Depends(get_db)
):
    return service.get_my_properties(
        db,
        current_user,
        pagination.skip,
        pagination.limit
    )


@router.get(
    "",
    response_model=list[PropertyResponse]
)
def search_properties(
    city: str | None = None,
    state: str | None = None,
    listing_type: ListingType | None = None,
    property_category: PropertyCategory | None = None,
    min_price: Decimal | None = Query(default=None, gt=0),
    max_price: Decimal | None = Query(default=None, gt=0),
    bedrooms: int | None = Query(default=None, ge=0),
    pagination: PaginationParams = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    filters = {
        "city": city,
        "state": state,
        "listing_type": listing_type,
        "property_category": property_category,
        "min_price": min_price,
        "max_price": max_price,
        "bedrooms": bedrooms
    }

    return service.get_properties(
        db,
        pagination.skip,
        pagination.limit,
        filters
    )


@router.get("/{property_id}", response_model=PropertyResponse)
def get_property(property_id: int, db: Session = Depends(get_db)):
    return service.get_property(db, property_id)


@router.patch("/{property_id}", response_model=PropertyResponse)
def update_property(
    property_id: int,
    data: PropertyUpdate,
    current_user: User = Depends(
        require_roles("Owner", "Agent")
    ),
    db: Session = Depends(get_db)
):
    return service.update_property(
        db, property_id, data, current_user
    )


@router.patch("/{property_id}/status", response_model=PropertyResponse)
def update_property_status(
    property_id: int,
    data: PropertyStatusUpdate,
    current_user: User = Depends(
        require_roles("Owner", "Agent")
    ),
    db: Session = Depends(get_db)
):
    return service.update_property_status(
        db,
        property_id,
        data.status,
        current_user
    )


@router.delete("/{property_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_property(
    property_id: int, 
    current_user: User = Depends(
        require_roles("Owner", "Agent", "Admin")
    ),
    db: Session = Depends(get_db),
):
    service.delete_property(db, property_id, current_user)
    return None