from fastapi import APIRouter
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.oauth import router as oauth_router

router = APIRouter(prefix="/v1")
router.include_router(auth_router)
router.include_router(oauth_router)
