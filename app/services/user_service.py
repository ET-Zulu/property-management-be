from fastapi import HTTPException, status
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schema.user import ProfileUpdateSchema
from app.core.redis_client import delete_key, delete_pattern


class UserService:
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo

    def update_profile(self, user: User, data: ProfileUpdateSchema) -> User:
        update_data = data.model_dump(exclude_unset=True)
        
        if not update_data:
            return user

        if "email" in update_data:
            new_email = update_data["email"]
            if new_email != user.email:
                existing = self.user_repo.get_by_email(new_email)
                if existing:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Email already registered"
                    )

        updated_user = self.user_repo.update_user(user, update_data)
        
        # Clear admin cache for this user and the users list
        delete_key(f"admin:user:{user.user_id}")
        delete_pattern("admin:users:list:*")

        return updated_user
