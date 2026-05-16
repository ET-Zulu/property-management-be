import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, UUID as SQLUuid, ForeignKey
from app.db.base import Base

class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(SQLUuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(SQLUuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    token = Column(String(512), unique=True, nullable=False)
    expires_at = Column(String, nullable=False)  # ISO format string
    used = Column(Boolean, default=False)

    def __repr__(self):
        return f"<PasswordResetToken {self.user_id} used={self.used}>"