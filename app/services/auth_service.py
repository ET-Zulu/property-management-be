from datetime import datetime, timedelta
from app.models.user import UserRole
from fastapi import HTTPException
from app.core.security import create_auth_tokens, hash_password, verify_password, REFRESH_TOKEN_EXPIRE_DAYS
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.repositories.token_repository import TokenRepository


class AuthService:

    def __init__(
        self,
        user_repo: UserRepository,
        token_repo: TokenRepository,
    ):
        self.user_repo = user_repo
        self.token_repo = token_repo

    def _issue_tokens(self, user: User):
        payload = {
            "sub": str(user.user_id),
            "email": user.email,
            "role": user.role.value if hasattr(user.role, "value") else user.role,
        }

        tokens = create_auth_tokens(payload) #Issue JWT access and refresh tokens for a user.

        # Store refresh token in database
        self.token_repo.create_refresh_token(
            user.user_id,
            tokens["refresh_token"],
            datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        )

        return tokens 

    async def register(self, data):
        existing_user = self.user_repo.get_by_email(data.email)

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
            role=UserRole.OWNER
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
                status_code=404,
                detail="Invalid credentials"
            )

        if not verify_password(data.password, user.password_hash):
            raise HTTPException(
                status_code=401,
                detail="Invalid credentials"
            )

        return self._issue_tokens(user)