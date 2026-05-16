from datetime import datetime, timedelta
import secrets
import os
import logging

from fastapi import APIRouter, HTTPException, Request, status, Depends

from app.core.dependencies import get_user_repository, get_token_repository
from app.core.oauth import oauth
from app.core.security import create_auth_tokens, hash_password, REFRESH_TOKEN_EXPIRE_DAYS
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.repositories.token_repository import TokenRepository

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/oauth/google", tags=["oauth"])


@router.get("/login")
async def google_login(request: Request):
    redirect_uri = os.getenv("OAUTH_REDIRECT_URI")
    if not redirect_uri:
        redirect_uri = str(request.url_for("google_callback"))

    logger.info(f"Starting Google OAuth redirect to Google (redirect_uri={redirect_uri})")
    return await oauth.google.authorize_redirect(request, redirect_uri)


@router.get("/callback", name="google_callback")
async def google_callback(
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    try:
        token = await oauth.google.authorize_access_token(request)
        userinfo = token.get("userinfo")

        if not userinfo:
            userinfo = await oauth.google.parse_id_token(request, token)

        if not userinfo:
            raise ValueError("Missing Google user information")

        email = userinfo.get("email")
        if not email:
            raise ValueError("Google account does not provide an email")

        user = user_repo.get_by_email(email)

        if not user:
            user = User(
                full_name=userinfo.get("name") or email,
                email=email,
                phone_number=None,
                password_hash=hash_password(secrets.token_urlsafe(32)),
                role=UserRole.OWNER,
            )
            user = user_repo.create_user(user)

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )

        payload = {
            "sub": str(user.user_id),
            "email": user.email,
            "role": user.role.value if hasattr(user.role, "value") else user.role,
        }
        tokens = create_auth_tokens(payload)
        token_repo.create_refresh_token(
            user.user_id,
            tokens["refresh_token"],
            datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        )

        return {
            "message": "Google authentication successful",
            "user": {
                "user_id": str(user.user_id),
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role.value if hasattr(user.role, "value") else user.role,
            },
            "tokens": tokens,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Google authentication failed: {exc}",
        ) from exc