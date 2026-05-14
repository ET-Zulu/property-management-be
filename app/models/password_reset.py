import uuid
from datetime import datetime
from sqlmodel import SQLModel, Field

class PasswordResetToken(SQLModel, table=True):
    __tablename__ = "password_reset_tokens"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.user_id")
    token: str
    expires_at: datetime
    used: bool = False