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


@router.get("/get-all-users-list", response_model=list[AdminUserResponse])
def get_all_users_list(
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
    "/get-user-count",
    response_model=list[RoleCountResponse]
)
def get_user_count_by_role(
    db: Session = Depends(get_db)
):
    return service.get_user_counts_by_role(db)


@router.get("/get-property-count", response_model=CountResponse)
def get_property_count(
    db: Session = Depends(get_db)
):
    return service.get_property_count(db)


@router.get(
    "/get-reported-users",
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
    "/get-reported-properties",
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
    "/suspend-user/{user_id}",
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
    "/suspend_property/{property_id}",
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
    "/get-pending-properties",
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
    "/approve-property/{property_id}",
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
    "/get-pending-agents",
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
    "/approve-agent/{user_id}",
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


@router.patch(
    "/reject-property/{property_id}",
    response_model=PropertyResponse
)
def reject_property(
    property_id: int,
    db: Session = Depends(get_db)
):
    return service.reject_property(db, property_id)


@router.patch(
    "/reject-agent/{user_id}",
    response_model=AdminUserResponse
)
def reject_agent(
    user_id: int,
    db: Session = Depends(get_db)
):
    return service.reject_agent(db, user_id)