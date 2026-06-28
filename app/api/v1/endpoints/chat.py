import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.repositories.chat_repository import ConversationRepository, MessageRepository
from app.repositories.property_repository import PropertyRepository
from app.services.chat_service import ChatService
from app.services.websocket_manager import manager
from app.schema.chat import (
    ConversationResponse,
    ConversationListResponse,
    PaginatedConversationResponse,
    MessageResponse,
    DealStatusUpdateSchema
)
from app.core.security import decode_token
from app.repositories.user_repository import UserRepository

router = APIRouter(prefix="/chat", tags=["chat"])

def get_chat_service(db: Session = Depends(get_db)) -> ChatService:
    return ChatService(
        conversation_repo=ConversationRepository(db),
        message_repo=MessageRepository(db),
        property_repo=PropertyRepository(db)
    )

@router.get("/conversations", response_model=PaginatedConversationResponse)
def get_conversations(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service)
):
    conversations, total = service.get_user_conversations(current_user, skip, limit)
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": conversations
    }

@router.post("/conversations", response_model=ConversationResponse)
def start_conversation(
    property_id: uuid.UUID = Form(...),
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service)
):
    return service.get_or_create_conversation(property_id, current_user)

@router.patch("/conversations/{conversation_id}/status", response_model=ConversationResponse)
def update_deal_status(
    conversation_id: uuid.UUID,
    data: DealStatusUpdateSchema,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service)
):
    return service.update_deal_status(conversation_id, data.deal_status, current_user)

@router.get("/conversations/{conversation_id}/messages", response_model=dict)
def get_messages(
    conversation_id: uuid.UUID,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service)
):
    messages, total = service.get_messages(conversation_id, current_user, skip, limit)
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": [MessageResponse.model_validate(m) for m in messages]
    }

@router.post("/conversations/{conversation_id}/files", response_model=MessageResponse)
async def upload_chat_file(
    conversation_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service)
):
    return await service.upload_file_and_send(conversation_id, file, current_user)


async def get_user_from_token(token: str, db: Session) -> Optional[User]:
    try:
        payload = decode_token(token, expected_type="access")
        user_id = payload.get("sub")
        if not user_id:
            return None
        user_repo = UserRepository(db)
        user = user_repo.get_by_id(uuid.UUID(str(user_id)))
        if not user or not user.is_active:
            return None
        return user
    except Exception:
        return None


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str,
    db: Session = Depends(get_db)
):
    user = await get_user_from_token(token, db)
    if not user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    user_id = str(user.user_id)
    await manager.connect(websocket, user_id)

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            
            if msg_type == "ping":
                await manager.ping(user_id)
            
            elif msg_type == "chat_message":
                conv_id = data.get("conversation_id")
                content = data.get("content")
                if conv_id and content:
                    service = get_chat_service(db)
                    await service.send_message(
                        conversation_id=uuid.UUID(conv_id),
                        current_user=user,
                        content=content
                    )
            
            elif msg_type == "typing":
                conv_id = data.get("conversation_id")
                if conv_id:
                    service = get_chat_service(db)
                    conv = service.conversation_repo.get_by_id(uuid.UUID(conv_id))
                    if conv:
                        target_user_id = conv.owner_id if user.user_id == conv.buyer_id else conv.buyer_id
                        await manager.broadcast_typing(str(conv_id), user_id, str(target_user_id))
            
            elif msg_type == "mark_seen":
                conv_id = data.get("conversation_id")
                if conv_id:
                    service = get_chat_service(db)
                    await service.mark_messages_as_seen(uuid.UUID(conv_id), user)

    except WebSocketDisconnect:
        await manager.disconnect(websocket, user_id)
    except Exception as e:
        pass
