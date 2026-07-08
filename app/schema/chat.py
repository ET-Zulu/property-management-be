import uuid
from datetime import datetime
from typing import Optional, List, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.chat import DealStatus
from app.schema.user import UserResponse
from app.schema.property import PropertyResponse


# ─── Allowed file types for chat attachments ──────────────────────────────────

ALLOWED_FILE_TYPES = Literal[
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
]


# ─── Message schemas ──────────────────────────────────────────────────────────


class MessageBase(BaseModel):
    content: Optional[str] = Field(
        default=None,
        max_length=5000,
        description="Text content of the message (max 5 000 characters).",
    )
    file_url: Optional[str] = Field(
        default=None,
        description="URL of an uploaded attachment.",
    )
    file_type: Optional[str] = Field(
        default=None,
        description=(
            "MIME type of the attachment. "
            "Allowed: image/jpeg, image/png, image/gif, image/webp, "
            "application/pdf, application/msword, "
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document, "
            "text/plain."
        ),
    )

    @field_validator("content")
    @classmethod
    def content_not_blank(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            stripped = value.strip()
            if not stripped:
                raise ValueError("Message content cannot be blank or whitespace only.")
            return stripped
        return value

    @field_validator("file_type")
    @classmethod
    def validate_file_type(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        allowed = {
            "image/jpeg",
            "image/png",
            "image/gif",
            "image/webp",
            "application/pdf",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "text/plain",
        }
        if value not in allowed:
            raise ValueError(
                f"Unsupported file type '{value}'. "
                f"Allowed types: {', '.join(sorted(allowed))}."
            )
        return value

    @field_validator("file_url")
    @classmethod
    def validate_file_url(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not value.startswith(("http://", "https://")):
            raise ValueError("file_url must be a valid HTTP or HTTPS URL.")
        return value

    @model_validator(mode="after")
    def require_content_or_file(self) -> "MessageBase":
        """A message must have either text content or a file attachment."""
        if not self.content and not self.file_url:
            raise ValueError(
                "A message must include either 'content' (text) "
                "or 'file_url' (attachment) — both cannot be empty."
            )
        if self.file_url and not self.file_type:
            raise ValueError(
                "When 'file_url' is provided, 'file_type' is required. "
                "Please specify the MIME type of the attachment."
            )
        return self


class MessageCreate(MessageBase):
    conversation_id: uuid.UUID = Field(
        description="UUID of the conversation this message belongs to."
    )


class MessageResponse(MessageBase):
    model_config = ConfigDict(from_attributes=True)

    message_id: uuid.UUID
    conversation_id: uuid.UUID
    sender_id: uuid.UUID
    is_seen: bool
    created_at: datetime
    updated_at: datetime


# ─── Conversation schemas ─────────────────────────────────────────────────────


class ConversationBase(BaseModel):
    property_id: uuid.UUID = Field(
        description="UUID of the property this conversation is about."
    )


class ConversationCreate(ConversationBase):
    pass


class ConversationResponse(ConversationBase):
    model_config = ConfigDict(from_attributes=True)

    conversation_id: uuid.UUID
    buyer_id: uuid.UUID
    owner_id: uuid.UUID
    deal_status: DealStatus
    created_at: datetime
    updated_at: datetime
    buyer: UserResponse
    owner: UserResponse
    property: PropertyResponse
    messages: List[MessageResponse] = []


class ConversationListResponse(ConversationBase):
    model_config = ConfigDict(from_attributes=True)

    conversation_id: uuid.UUID
    buyer_id: uuid.UUID
    owner_id: uuid.UUID
    deal_status: DealStatus
    created_at: datetime
    updated_at: datetime
    buyer: UserResponse
    owner: UserResponse
    property: PropertyResponse


class PaginatedConversationResponse(BaseModel):
    total: int
    skip: int
    limit: int
    data: List[ConversationListResponse]


# ─── Deal-status update schema ────────────────────────────────────────────────


class DealStatusUpdateSchema(BaseModel):
    deal_status: DealStatus = Field(
        description=(
            f"New status for the deal. "
            f"Allowed values: {[s.value for s in DealStatus]}."
        )
    )

    @field_validator("deal_status", mode="before")
    @classmethod
    def validate_deal_status(cls, value: str) -> str:
        allowed = {s.value for s in DealStatus}
        if isinstance(value, str) and value not in allowed:
            raise ValueError(
                f"'{value}' is not a valid deal status. "
                f"Choose one of: {', '.join(sorted(allowed))}."
            )
        return value
