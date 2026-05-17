from fastapi import APIRouter
from app.api.v1.router import router as v1_router
from app.api.v1.endpoints import property

api_router d= APIRouter(prefix="/api")
api_router.include_router(v1_router)
api_router.include_router(property.router)
