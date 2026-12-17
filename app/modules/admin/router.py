from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.common.pagination import PaginationParams, get_pagination

from app.modules.admin.schemas import (
    SuspendRequest,
    AdminUserResponse,
    CountResponse,
    RoleCountResponse
)

from app.modules.admin import service

from app.modules.properties.schemas import PropertyResponse
from app.modules.properties import service as property_service

from app.modules.reports.schemas import (
    ReportedUserResponse,
    ReportedListingResponse
)


# Every endpoint in this router requires an Admin account.
router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[
        Depends(require_roles("Admin"))
    ]
)


@router.get("/users", response_model=list[AdminUserResponse])
def get_users(
    role: str | None = None,
    pagination: PaginationParams = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return service.get_users(
        db,
        role,
        pagination.skip,
        pagination.limit
    )


@router.get(
    "/users/count",
    response_model=list[RoleCountResponse]
)
def get_user_counts(
    db: Session = Depends(get_db)
):
    return service.get_user_counts_by_role(db)


@router.get("/properties/count", response_model=CountResponse)
def get_property_count(
    db: Session = Depends(get_db)
):
    return service.get_property_count(db)


@router.get(
    "/reports/users",
    response_model=list[ReportedUserResponse]
)
def get_reported_users(
    role: str | None = None,
    pagination: PaginationParams = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return service.get_reported_users(
        db,
        pagination.skip,
        pagination.limit,
        role
    )


@router.get(
    "/reports/properties",
    response_model=list[ReportedListingResponse]
)
def get_reported_properties(
    pagination: PaginationParams = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return service.get_reported_properties(
        db,
        pagination.skip,
        pagination.limit
    )


@router.patch(
    "/users/{user_id}/suspend",
    response_model=AdminUserResponse
)
def suspend_user(
    user_id: int,
    data: SuspendRequest,
    db: Session = Depends(get_db)
):
    return service.suspend_user(
        db,
        user_id,
        data.reason
    )


@router.patch(
    "/properties/{property_id}/suspend",
    response_model=PropertyResponse
)
def suspend_property(
    property_id: int,
    data: SuspendRequest,
    db: Session = Depends(get_db)
):
    return service.suspend_property(
        db,
        property_id,
        data.reason
    )


@router.get(
    "/properties/pending",
    response_model=list[PropertyResponse]
)
def get_pending_properties(
    pagination: PaginationParams = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return property_service.get_pending_properties(
        db,
        pagination.skip,
        pagination.limit
    )


@router.patch(
    "/properties/{property_id}/approve",
    response_model=PropertyResponse
)
def approve_property(
    property_id: int,
    db: Session = Depends(get_db)
):
    return service.approve_property(
        db,
        property_id
    )


@router.get(
    "/agents/pending",
    response_model=list[AdminUserResponse]
)
def get_pending_agents(
    pagination: PaginationParams = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return service.get_pending_agents(
        db,
        pagination.skip,
        pagination.limit
    )


@router.patch(
    "/agents/{user_id}/approve",
    response_model=AdminUserResponse
)
def approve_agent(
    user_id: int,
    db: Session = Depends(get_db)
):
    return service.approve_agent(
        db,
        user_id
    )