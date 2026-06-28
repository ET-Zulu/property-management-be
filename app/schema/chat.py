import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict

from app.models.chat import DealStatus
from app.schema.user import UserResponse
from app.schema.property import PropertyResponse


class MessageBase(BaseModel):
    content: Optional[str] = None
    file_url: Optional[str] = None
    file_type: Optional[str] = None


class MessageCreate(MessageBase):
    conversation_id: uuid.UUID


class MessageResponse(MessageBase):
    model_config = ConfigDict(from_attributes=True)

    message_id: uuid.UUID
    conversation_id: uuid.UUID
    sender_id: uuid.UUID
    is_seen: bool
    created_at: datetime
    updated_at: datetime


class ConversationBase(BaseModel):
    property_id: uuid.UUID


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


class DealStatusUpdateSchema(BaseModel):
    deal_status: DealStatus
