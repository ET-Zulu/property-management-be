from __future__ import annotations
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.password_reset import PasswordResetToken
from app.models.refresh_token import RefreshToken
from app.models.user import User


class UserRepository:
    """
    Database-backed repository for user-related operations.
    All data is persisted to PostgreSQL via SQLAlchemy ORM.
    """

    def __init__(self, session: Session):
        """Initialize with SQLAlchemy database session."""
        self.session = session

    def get_by_email(self, email: str) -> User | None:
        """Retrieve user by email address."""
        return self.session.query(User).filter(
            User.email == email
        ).first()

    def get_by_id(self, user_id) -> User | None:
        """Retrieve user by user_id."""
        return self.session.query(User).filter(
            User.user_id == user_id
        ).first()

    def list_users(self) -> list[User]:
        """List all active users."""
        return self.session.query(User).filter(User.is_active == True).all()

    def create_user(self, user: User) -> User:
        """Create a new user in the database."""
        # Check if email already exists
        existing = self.session.query(User).filter(
            User.email == user.email
        ).first()
        if existing:
            raise ValueError("Email already exists")

        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user

    def update_user_password(self, user_id, password_hash: str) -> User | None:
        """Update user's password hash."""
        user = self.session.query(User).filter(
            User.user_id == user_id
        ).first()
        if not user:
            return None

        user.password_hash = password_hash
        self.session.commit()
        self.session.refresh(user)
        return user

    # =========================================================================
    # REFRESH TOKEN OPERATIONS
    # =========================================================================
    def create_refresh_token(self, user_id, token: str, expires_at: datetime) -> RefreshToken:
        """Create a refresh token for a user."""
        refresh_token = RefreshToken(
            user_id=user_id,
            token=token,
            expires_at=expires_at.isoformat(),  # Store as ISO string
            revoked=False,
        )
        self.session.add(refresh_token)
        self.session.commit()
        self.session.refresh(refresh_token)
        return refresh_token

    def get_refresh_token(self, token: str) -> RefreshToken | None:
        """Retrieve refresh token by token string."""
        return self.session.query(RefreshToken).filter(
            RefreshToken.token == token
        ).first()

    def revoke_refresh_token(self, token: str) -> RefreshToken | None:
        """Mark a refresh token as revoked."""
        refresh_token = self.session.query(RefreshToken).filter(
            RefreshToken.token == token
        ).first()
        if refresh_token:
            refresh_token.revoked = True
            self.session.commit()
            self.session.refresh(refresh_token)
        return refresh_token

    def revoke_refresh_tokens_for_user(self, user_id) -> int:
        """Revoke all refresh tokens for a user (for logout/password change)."""
        refresh_tokens = self.session.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked == False
        ).all()
        
        count = 0
        for rt in refresh_tokens:
            rt.revoked = True
            count += 1
        
        self.session.commit()
        return count

    # =========================================================================
    # PASSWORD RESET TOKEN OPERATIONS
    # =========================================================================
    def create_password_reset_token(self, user_id, token: str, expires_at: datetime) -> PasswordResetToken:
        """Create a password reset token for a user."""
        password_reset_token = PasswordResetToken(
            user_id=user_id,
            token=token,
            expires_at=expires_at.isoformat(),  # Store as ISO string
            used=False,
        )
        self.session.add(password_reset_token)
        self.session.commit()
        self.session.refresh(password_reset_token)
        return password_reset_token

    def get_password_reset_token(self, token: str) -> PasswordResetToken | None:
        """Retrieve password reset token by token string."""
        return self.session.query(PasswordResetToken).filter(
            PasswordResetToken.token == token
        ).first()

    def mark_password_reset_token_used(self, token: str) -> PasswordResetToken | None:
        """Mark a password reset token as used."""
        password_reset_token = self.session.query(PasswordResetToken).filter(
            PasswordResetToken.token == token
        ).first()
        if password_reset_token:
            password_reset_token.used = True
            self.session.commit()
            self.session.refresh(password_reset_token)
        return password_reset_token