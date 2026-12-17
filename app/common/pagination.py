from pydantic import BaseModel, Field
from fastapi import Query


class PaginationParams(BaseModel):
    """
    Common pagination parameters used by list endpoints.
    """

    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=100)


def get_pagination(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100)
) -> PaginationParams:
    """
    Reusable function dependency for pagination.

    FastAPI extracts skip and limit from query parameters,
    validates them, and creates PaginationParams.
    """

    return PaginationParams(
        skip=skip,
        limit=limit
    )
