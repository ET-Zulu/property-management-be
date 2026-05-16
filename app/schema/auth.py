from pydantic import BaseModel, EmailStr, field_validator
from app.models.user import UserRole

class RegisterSchema(BaseModel):
    full_name: str
    email: EmailStr
    phone_number: str | None = None
    password: str
    role: UserRole

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        if len(value) < 8:
            raise ValueError("Password too short")
        return value


class LoginSchema(BaseModel):
    email: EmailStr
    password: str