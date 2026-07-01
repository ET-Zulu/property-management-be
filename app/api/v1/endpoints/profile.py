from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db, get_user_repository
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schema.user import ProfileUpdateSchema, UserResponse
from app.services.user_service import UserService


router = APIRouter(prefix="/profile", tags=["profile"])


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(user_repo=UserRepository(db))


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update current user's profile",
    description="Update the authenticated user's profile information, including name, email, phone, and role (cannot update to ADMIN).",
)
def update_profile(
    data: ProfileUpdateSchema,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    updated_user = service.update_profile(current_user, data)
    return updated_user
