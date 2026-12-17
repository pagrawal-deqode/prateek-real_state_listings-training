from fastapi import FastAPI

from app.database import models
from app.api.router import api_router


app = FastAPI(
    title="Real Estate Listings API",
    description="API for managing real estate property listings",
    version="1.0.0"
)

app.include_router(
    api_router,
    prefix="/api/v1"
)


@app.get("/health")
def health():
    return {
        "status": True,
        "message": "Welcome to Real Estate Listings API"
    }