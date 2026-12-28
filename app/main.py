from fastapi import FastAPI, Depends, HTTPException, status
from app.database import models
from app.api.router import api_router
from app.core.middleware import register_cors_middleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from redis.exceptions import RedisError

from app.database.session import get_db
from app.integrations.redis_client import cache_redis

app = FastAPI(
    title="Real Estate Listings API",
    description="API for managing real estate property listings",
    version="1.0.0"
)

# Register middleware
register_cors_middleware(app)

app.include_router(
    api_router,
    prefix="/api/v1"
)


@app.get("/health", tags=["Health"])
def health(db: Session = Depends(get_db)):

    try:
        # Check PostgreSQL connectivity
        db.execute(text("SELECT 1"))

        # Check Redis connectivity
        cache_redis.ping()

        return {
            "status": True,
            "message": "Real Estate Listings API is healthy",
            "services": {
                "database": "connected",
                "redis": "connected"
            }
        }

    except (SQLAlchemyError, RedisError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": False,
                "message": "One or more application dependencies are unavailable"
            }
        )
