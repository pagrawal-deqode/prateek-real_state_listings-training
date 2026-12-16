from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.modules.users.models import User
from app.modules.admin.schemas import (
    SuspendRequest,
    AdminUserResponse,
    CountResponse,
    RoleCountResponse
)
from app.modules.admin import service
from app.modules.properties.schemas import PropertyResponse
from app.modules.reports.schemas import (
    ReportedUserResponse,
    ReportedListingResponse
)
from app.modules.properties import service as property_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", response_model=list[AdminUserResponse])
def get_users(
    role: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return service.get_users(db, role, skip, limit)


@router.get("/users/count", response_model=list[RoleCountResponse])
def get_user_counts(
    current_user: User = Depends(require_roles("Admin")), 
    db: Session = Depends(get_db)
):
    return service.get_user_counts_by_role(db)


@router.get("/properties/count", response_model=CountResponse)
def get_property_count(
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return service.get_property_count(db)


@router.get("/reports/users", response_model=list[ReportedUserResponse])
def get_reported_users(
    role: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return service.get_reported_users(db, skip, limit, role)


@router.get("/reports/properties", response_model=list[ReportedListingResponse])
def get_reported_properties(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return service.get_reported_properties(db, skip, limit)


@router.patch("/users/{user_id}/suspend", response_model=AdminUserResponse)
def suspend_user(
    user_id: int,
    data: SuspendRequest,
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return service.suspend_user(db, user_id, data.reason)


@router.patch(
    "/properties/{property_id}/suspend",
    response_model=PropertyResponse
)
def suspend_property(
    property_id: int,
    data: SuspendRequest,
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return service.suspend_property(db, property_id, data.reason)


@router.get("/properties/pending", response_model=list[PropertyResponse])
def get_pending_properties(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return property_service.get_pending_properties(db, skip, limit)


@router.patch(
    "/properties/{property_id}/approve",
    response_model=PropertyResponse
)
def approve_property(
    property_id: int,
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return service.approve_property(db, property_id)


@router.get("/agents/pending", response_model=list[AdminUserResponse])
def get_pending_agents(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return service.get_pending_agents(db, skip, limit)


@router.patch("/agents/{user_id}/approve", response_model=AdminUserResponse)
def approve_agent(
    user_id: int,
    current_user: User = Depends(require_roles("Admin")),
    db: Session = Depends(get_db)
):
    return service.approve_agent(db, user_id)