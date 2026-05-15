from fastapi import HTTPException
from app.core.security import hash_password,verify_password
from app.models.user import User

class AuthService:

    def __init__(
        self,
        user_repo,
        token_service
    ):
        self.user_repo = user_repo
        self.token_service = token_service

    async def register(self, data):

        existing_user = self.user_repo.get_by_email(
            data.email
        )

        if existing_user:
            raise HTTPException(
                status_code=400,
                detail="Email already exists"
            )

        hashed = hash_password(data.password)

        user = User(
            full_name=data.full_name,
            email=data.email,
            password_hash=hashed,
            role=data.role
        )

        created_user = self.user_repo.create_user(user)

        return self.token_service.generate_auth_tokens(
            created_user
        )
    
    async def login(self, data):

        user = self.user_repo.get_by_email(data.email)

        if not user:
            raise HTTPException(
                status_code=401,
                detail="Invalid credentials"
            )

        if not verify_password(
            data.password,
            user.password_hash
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid credentials"
            )

        return self.token_service.generate_auth_tokens(
            user
        )