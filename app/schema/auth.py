from pydantic import BaseModel, EmailStr, field_validator

from app.models.user import UserRole


class RegisterSchema(BaseModel):
    full_name: str
    email: EmailStr
    phone_number: str | None = None
    password: str
    role: UserRole = UserRole.OWNER

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        if len(value) < 8:
            raise ValueError("Password too short")
        return value

    @field_validator("role")
    @classmethod
    def validate_role(cls, value):
        if value == UserRole.ADMIN:
            raise ValueError("Cannot register as an admin")
        return value


class LoginSchema(BaseModel):
    email: EmailStr
    password: str