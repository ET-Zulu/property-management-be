from __future__ import annotations
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.password_reset import PasswordResetToken
from app.models.refresh_token import RefreshToken


class TokenRepository:

    def __init__(self, session: Session):
        self.session = session

    def create_refresh_token(self, user_id, token: str, expires_at: datetime) -> RefreshToken:
        refresh_token = RefreshToken(
            user_id=user_id,
            token=token,
            expires_at=expires_at.isoformat(),
            revoked=False,
        )
        self.session.add(refresh_token)
        self.session.commit()
        self.session.refresh(refresh_token)
        return refresh_token

    def get_refresh_token(self, token: str) -> RefreshToken | None:
        
        return self.session.query(RefreshToken).filter(
            RefreshToken.token == token
        ).first()

    def revoke_refresh_token(self, token: str) -> RefreshToken | None:
        
        refresh_token = self.session.query(RefreshToken).filter(
            RefreshToken.token == token
        ).first()
        if refresh_token:
            refresh_token.revoked = True  # Mark a specific refresh token as revoked.
            self.session.commit()
            self.session.refresh(refresh_token)
        return refresh_token

    def revoke_refresh_tokens_for_user(self, user_id) -> int:
        
        refresh_tokens = self.session.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked == False   # Revoke all active refresh tokens for a user.
        ).all()
        
        count = 0
        for rt in refresh_tokens:
            rt.revoked = True
            count += 1
        
        if count > 0:
            self.session.commit()
        return count

    def create_password_reset_token(self, user_id, token_hash: str, expires_at: datetime) -> PasswordResetToken:
        password_reset_token = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at.isoformat(),
            used=False,
        )
        self.session.add(password_reset_token)
        self.session.commit()
        self.session.refresh(password_reset_token)
        return password_reset_token

    def get_password_reset_token(self, token_hash: str) -> PasswordResetToken | None:
        return self.session.query(PasswordResetToken).filter(
            PasswordResetToken.token_hash == token_hash
        ).first()

    def delete_password_reset_token(self, token_hash: str) -> bool:
        """Delete the reset token row so the link can never be reused."""
        password_reset_token = self.session.query(PasswordResetToken).filter(
            PasswordResetToken.token_hash == token_hash
        ).first()
        if password_reset_token:
            self.session.delete(password_reset_token)
            self.session.commit()
            return True
        return False

    def mark_password_reset_token_used(self, token_hash: str) -> PasswordResetToken | None:
        password_reset_token = self.session.query(PasswordResetToken).filter(
            PasswordResetToken.token_hash == token_hash
        ).first()
        if password_reset_token:
            password_reset_token.used = True  # Prevents reuse of the same reset token.
            self.session.commit()
            self.session.refresh(password_reset_token)
        return password_reset_token
