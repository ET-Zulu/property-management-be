import re

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.models.user import UserRole

# ─── Password rules (reused across schemas) ────────────────────────────────────

_PASSWORD_MIN_LEN = 8
_PASSWORD_MAX_LEN = 128

_PHONE_PATTERN = re.compile(r"^\+?[1-9]\d{6,14}$")


def _validate_password_strength(value: str) -> str:
    """Shared password-strength validator with a clear error per failing rule."""
    errors: list[str] = []

    if len(value) < _PASSWORD_MIN_LEN:
        errors.append(f"at least {_PASSWORD_MIN_LEN} characters")
    if len(value) > _PASSWORD_MAX_LEN:
        errors.append(f"no more than {_PASSWORD_MAX_LEN} characters")
    if not re.search(r"[A-Z]", value):
        errors.append("at least one uppercase letter (A-Z)")
    if not re.search(r"[a-z]", value):
        errors.append("at least one lowercase letter (a-z)")
    if not re.search(r"\d", value):
        errors.append("at least one digit (0-9)")
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-]", value):
        errors.append("at least one special character (!@#$%^&* etc.)")

    if errors:
        raise ValueError("Password must contain: " + ", ".join(errors) + ".")

    return value


# ─── Schemas ───────────────────────────────────────────────────────────────────


class RegisterSchema(BaseModel):
    full_name: str = Field(
        min_length=2,
        max_length=100,
        description="Full legal name (2–100 characters)",
    )
    email: EmailStr = Field(description="Valid email address")
    phone_number: str | None = Field(
        default=None,
        description="International phone number (e.g. +251912345678)",
    )
    password: str = Field(
        min_length=_PASSWORD_MIN_LEN,
        max_length=_PASSWORD_MAX_LEN,
        description="Strong password (8–128 chars, upper, lower, digit, special)",
    )
    role: UserRole = Field(
        default=UserRole.OWNER,
        description="Account role — cannot self-register as ADMIN",
    )

    # ── field-level validators ────────────────────────────────────────────────

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name cannot be blank or whitespace only.")
        if not re.match(r"^[A-Za-z\u00C0-\u024F\s'\-]+$", value):
            raise ValueError(
                "Full name may only contain letters, spaces, hyphens, and apostrophes."
            )
        return value

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not _PHONE_PATTERN.match(value):
            raise ValueError(
                "Phone number must be in international format "
                "(e.g. +251912345678) and be 7–15 digits."
            )
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_password_strength(value)

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: UserRole) -> UserRole:
        if value == UserRole.ADMIN:
            raise ValueError(
                "Registering as ADMIN is not allowed. "
                "Contact a system administrator to grant this role."
            )
        return value


class LoginSchema(BaseModel):
    email: EmailStr = Field(description="Registered email address")
    password: str = Field(
        min_length=1,
        description="Account password",
    )

    @field_validator("password")
    @classmethod
    def password_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Password cannot be blank.")
        return value