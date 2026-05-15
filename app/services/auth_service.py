from datetime import datetime, timedelta

from fastapi import HTTPException
from app.core.security import create_auth_tokens, hash_password, verify_password
from app.models.user import User

class AuthService:

    def __init__(
        self,
        user_repo,
        token_service=None
    ):
        self.user_repo = user_repo
        self.token_service = token_service

    def _issue_tokens(self, user):
        payload = {
            "sub": str(user.user_id),
            "email": user.email,
            "role": user.role.value if hasattr(user.role, "value") else user.role,
        }

        if self.token_service and hasattr(self.token_service, "generate_auth_tokens"):
            return self.token_service.generate_auth_tokens(user)

        tokens = create_auth_tokens(payload)

        if hasattr(self.user_repo, "create_refresh_token"):
            self.user_repo.create_refresh_token(
                user.user_id,
                tokens["refresh_token"],
                datetime.utcnow() + timedelta(days=7),
            )

        return tokens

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
            phone_number=data.phone_number,
            password_hash=hashed,
            role=data.role
        )

        try:
            created_user = self.user_repo.create_user(user)
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc)
            ) from exc

        return self._issue_tokens(created_user)
    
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

        return self._issue_tokens(user)