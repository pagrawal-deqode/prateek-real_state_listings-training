from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.modules.users.models import User
from app.modules.reports.schemas import (
    ReportUserCreate,
    ReportPropertyCreate,
    ReportedUserResponse,
    ReportedListingResponse
)
from app.modules.reports import service

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.post("/report-user/{user_id}", response_model=ReportedUserResponse, status_code=201)
def report_user(
    user_id: int,
    data: ReportUserCreate,
    current_user: User = Depends(
        require_roles("Buyer/Tenant", "Owner", "Agent")
    ),
    db: Session = Depends(get_db)
):
    return service.report_user(
        db, user_id, current_user, data.reason
    )


@router.post(
    "/report-property/{property_id}",
    response_model=ReportedListingResponse,
    status_code=201
)
def report_property(
    property_id: int,
    data: ReportPropertyCreate,
    current_user: User = Depends(
        require_roles("Buyer/Tenant")
    ),
    db: Session = Depends(get_db)
):
    return service.report_property(
        db, property_id, current_user, data.reason
    )