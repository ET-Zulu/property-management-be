from fastapi import APIRouter

from app.api.v1.endpoints.admin import router as admin_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.oauth import router as oauth_router
from app.api.v1.endpoints.payment import router as payment_router
from app.api.v1.endpoints.property import router as property_router
from app.api.v1.endpoints.feedback import router as feedback_router
from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.profile import router as profile_router

router = APIRouter(prefix="/v1")
router.include_router(auth_router)
router.include_router(oauth_router)
router.include_router(admin_router)
router.include_router(property_router)
router.include_router(payment_router)
router.include_router(feedback_router)
router.include_router(chat_router)
router.include_router(profile_router)
