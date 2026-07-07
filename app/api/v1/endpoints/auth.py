from datetime import datetime, timedelta
import secrets

from fastapi import APIRouter, HTTPException, status, Depends
from fastapi_limiter.depends import RateLimiter

from app.core.dependencies import get_user_repository, get_token_repository
from app.core.security import create_auth_tokens, hash_password, REFRESH_TOKEN_EXPIRE_DAYS, hash_token
from app.utils.email import EmailService
from app.repositories.user_repository import UserRepository
from app.repositories.token_repository import TokenRepository
from app.schema.auth import LoginSchema, RegisterSchema
from app.schema.password_reset import ForgotPasswordSchema, ResetPasswordSchema
from app.schema.token import LogoutRequest, RefreshTokenRequest, TokenResponse
from app.services.auth_service import AuthService


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, dependencies=[Depends(RateLimiter(times=5, seconds=60))])
async def register(
    data: RegisterSchema,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    auth_service = AuthService(user_repo, token_repo)
    return await auth_service.register(data)


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(RateLimiter(times=10, seconds=60))])
async def login(
    data: LoginSchema,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    auth_service = AuthService(user_repo, token_repo)
    return await auth_service.login(data)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    data: RefreshTokenRequest,
    token_repo: TokenRepository = Depends(get_token_repository),
    user_repo: UserRepository = Depends(get_user_repository),
):
    token_record = token_repo.get_refresh_token(data.refresh_token)

    if not token_record or token_record.revoked or token_record.expires_at < datetime.utcnow().isoformat():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user = user_repo.get_by_id(token_record.user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    token_repo.revoke_refresh_token(data.refresh_token)

    payload = {
        "sub": str(user.user_id),
        "email": user.email,
        "role": user.role.value if hasattr(user.role, "value") else user.role,
    }
    response = create_auth_tokens(payload)

    token_repo.create_refresh_token(
        user.user_id,
        response["refresh_token"],
        datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )

    return TokenResponse(**response)


@router.post("/logout")
async def logout(
    data: LogoutRequest,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    token_record = token_repo.get_refresh_token(data.refresh_token)

    if token_record:
        token_repo.revoke_refresh_token(data.refresh_token)

    return {"message": "Logged out successfully"}


@router.post("/forgot-password", dependencies=[Depends(RateLimiter(times=3, seconds=60))])
async def forgot_password(
    data: ForgotPasswordSchema,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    user = user_repo.get_by_email(data.email)

    if not user:
        return {"message": "If the account exists, a reset token was generated"}

    token = secrets.token_urlsafe(32)
    hashed_token = hash_token(token)
    expires_at = datetime.utcnow() + timedelta(minutes=30)
    token_repo.create_password_reset_token(user.user_id, hashed_token, expires_at)

    email_service = EmailService()
    email_service.send_reset_password_email(user.email, user.full_name, token)

    return {
        "message": "If the account exists, a reset token was generated",
    }


@router.post("/reset-password", dependencies=[Depends(RateLimiter(times=5, seconds=60))])
async def reset_password(
    data: ResetPasswordSchema,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    hashed_token = hash_token(data.token)
    token_record = token_repo.get_password_reset_token(hashed_token)

    if (
        not token_record
        or token_record.used
        or token_record.expires_at < datetime.utcnow().isoformat()
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    user = user_repo.get_by_id(token_record.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user_repo.update_user_password(user.user_id, hash_password(data.new_password))
    token_repo.revoke_refresh_tokens_for_user(user.user_id)
    token_repo.delete_password_reset_token(hashed_token)  # Hard-delete so the link can never be reused

    return {"message": "Password reset successful"}