import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import bcrypt
from app.db.base import Base, TimestampMixin

# SRS Section 6.2 Page 11 - ONLY OWNER and ADMIN roles
class UserRole:
    OWNER = "OWNER"
    ADMIN = "ADMIN"

class User(Base, TimestampMixin):
    __tablename__ = "users"
    
    # Primary Key
    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Personal Information (matches SRS page 11 exactly)
    full_name = Column(String(200), nullable=False)
    email = Column(String(320), unique=True, nullable=False, index=True)
    phone_number = Column(String(30), nullable=True)
    
    # Authentication - bcrypt hashed per SRS
    password_hash = Column(String(256), nullable=False)
    
    # Role - SRS page 11 says ONLY: OWNER, ADMIN
    role = Column(SQLEnum(UserRole.OWNER, UserRole.ADMIN, name="user_role"), nullable=False)
    
    # Account status - soft delete per SRS
    is_active = Column(Boolean, default=True)
    
    def set_password(self, password: str):
        """Hash password using bcrypt (12 rounds per SRS)"""
        salt = bcrypt.gensalt(rounds=12)
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def check_password(self, password: str) -> bool:
        """Verify password against stored hash"""
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))
    
    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
