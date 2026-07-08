from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schema.auth import _validate_password_strength


class ForgotPasswordSchema(BaseModel):
    email: EmailStr = Field(description="Email address linked to your account")


class ResetPasswordSchema(BaseModel):
    token: str = Field(min_length=1, description="Password-reset token from email")
    new_password: str = Field(
        min_length=8,
        max_length=128,
        description="New strong password",
    )

    @field_validator("token")
    @classmethod
    def token_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Reset token cannot be blank.")
        return value

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return _validate_password_strength(value)