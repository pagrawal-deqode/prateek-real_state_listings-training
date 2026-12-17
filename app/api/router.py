from fastapi import APIRouter

from app.modules.users.router import router as users_router
from app.modules.auth.router import router as auth_router
from app.modules.properties.router import router as properties_router
from app.modules.favorites.router import router as favorites_router
from app.modules.inquiries.router import router as inquiries_router
from app.modules.reports.router import router as reports_router
from app.modules.admin.router import router as admin_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(properties_router)
api_router.include_router(favorites_router)
api_router.include_router(inquiries_router)
api_router.include_router(reports_router)
api_router.include_router(admin_router)