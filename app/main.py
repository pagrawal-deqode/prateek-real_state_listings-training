from fastapi import FastAPI

# Import all models first so SQLAlchemy registers every relationship.
from app.database import models

from app.modules.users.router import router as users_router
from app.modules.auth.router import router as auth_router
from app.modules.properties.router import router as properties_router
from app.modules.favorites.router import router as favorites_router
from app.modules.inquiries.router import router as inquiries_router
from app.modules.reports.router import router as reports_router
from app.modules.admin.router import router as admin_router

app = FastAPI(
    title="Real Estate Listings API",
    description="API for managing real estate property listings",
    version="1.0.0"
)

app.include_router(users_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(properties_router, prefix="/api/v1")
app.include_router(favorites_router, prefix="/api/v1")
app.include_router(inquiries_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {
        "status": True,
        "message": "Welcome to Real Estate Listings API"
    }