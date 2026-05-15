from __future__ import annotations

from datetime import datetime

from app.models.password_reset import PasswordResetToken
from app.models.refresh_token import RefreshToken
from app.models.user import User


_USERS_BY_ID: dict = {}
_USERS_BY_EMAIL: dict = {}
_REFRESH_TOKENS: dict = {}
_PASSWORD_RESET_TOKENS: dict = {}


class UserRepository:

    def __init__(self, session=None):
        self.session = session

    def get_by_email(self, email: str):
        return _USERS_BY_EMAIL.get(email.lower())

    def get_by_id(self, user_id):
        return _USERS_BY_ID.get(user_id)

    def list_users(self):
        return list(_USERS_BY_ID.values())

    def create_user(self, user: User):
        email_key = user.email.lower()

        if email_key in _USERS_BY_EMAIL:
            raise ValueError("Email already exists")

        _USERS_BY_ID[user.user_id] = user
        _USERS_BY_EMAIL[email_key] = user

        return user

    def update_user_password(self, user_id, password_hash: str):
        user = _USERS_BY_ID.get(user_id)
        if not user:
            return None

        user.password_hash = password_hash
        return user

    def create_refresh_token(self, user_id, token: str, expires_at: datetime):
        refresh_token = RefreshToken(
            user_id=user_id,
            token=token,
            expires_at=expires_at,
            revoked=False,
        )
        _REFRESH_TOKENS[token] = refresh_token
        return refresh_token

    def get_refresh_token(self, token: str):
        return _REFRESH_TOKENS.get(token)

    def revoke_refresh_token(self, token: str):
        refresh_token = _REFRESH_TOKENS.get(token)
        if refresh_token:
            refresh_token.revoked = True
        return refresh_token

    def revoke_refresh_tokens_for_user(self, user_id):
        for refresh_token in _REFRESH_TOKENS.values():
            if refresh_token.user_id == user_id:
                refresh_token.revoked = True

    def create_password_reset_token(self, user_id, token: str, expires_at: datetime):
        password_reset_token = PasswordResetToken(
            user_id=user_id,
            token=token,
            expires_at=expires_at,
            used=False,
        )
        _PASSWORD_RESET_TOKENS[token] = password_reset_token
        return password_reset_token

    def get_password_reset_token(self, token: str):
        return _PASSWORD_RESET_TOKENS.get(token)

    def mark_password_reset_token_used(self, token: str):
        password_reset_token = _PASSWORD_RESET_TOKENS.get(token)
        if password_reset_token:
            password_reset_token.used = True
        return password_reset_token