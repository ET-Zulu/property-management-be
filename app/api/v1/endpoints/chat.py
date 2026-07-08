import uuid
from typing import List, Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    UploadFile,
    File,
    Form,
    status,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.repositories.chat_repository import ConversationRepository, MessageRepository
from app.repositories.property_repository import PropertyRepository
from app.repositories.user_repository import UserRepository
from app.schema.chat import (
    ConversationResponse,
    ConversationListResponse,
    DealStatusUpdateSchema,
    MessageResponse,
    PaginatedConversationResponse,
)
from app.core.security import decode_token
from app.services.chat_service import ChatService
from app.services.websocket_manager import manager

router = APIRouter(prefix="/chat", tags=["chat"])


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _error(message: str, status_code: int = status.HTTP_400_BAD_REQUEST) -> JSONResponse:
    """Return a consistent error JSON response for chat routes."""
    return JSONResponse(
        status_code=status_code,
        content={"status": "error", "message": message},
    )


def get_chat_service(db: Session = Depends(get_db)) -> ChatService:
    return ChatService(
        conversation_repo=ConversationRepository(db),
        message_repo=MessageRepository(db),
        property_repo=PropertyRepository(db),
    )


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


# ─── HTTP routes ──────────────────────────────────────────────────────────────


@router.get("/conversations", response_model=PaginatedConversationResponse)
def get_conversations(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    if skip < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="'skip' must be 0 or greater.",
        )
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="'limit' must be between 1 and 100.",
        )
    conversations, total = service.get_user_conversations(current_user, skip, limit)
    return {"total": total, "skip": skip, "limit": limit, "data": conversations}


@router.post("/conversations", response_model=ConversationResponse)
def start_conversation(
    property_id: uuid.UUID = Form(..., description="UUID of the property to chat about"),
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    return service.get_or_create_conversation(property_id, current_user)


@router.patch(
    "/conversations/{conversation_id}/status",
    response_model=ConversationResponse,
)
def update_deal_status(
    conversation_id: uuid.UUID,
    data: DealStatusUpdateSchema,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    return service.update_deal_status(conversation_id, data.deal_status, current_user)


@router.get("/conversations/{conversation_id}/messages", response_model=dict)
def get_messages(
    conversation_id: uuid.UUID,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    if skip < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="'skip' must be 0 or greater.",
        )
    if limit < 1 or limit > 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="'limit' must be between 1 and 200.",
        )
    messages, total = service.get_messages(conversation_id, current_user, skip, limit)
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": [MessageResponse.model_validate(m) for m in messages],
    }


@router.post(
    "/conversations/{conversation_id}/files",
    response_model=MessageResponse,
)
async def upload_chat_file(
    conversation_id: uuid.UUID,
    file: UploadFile = File(..., description="Attachment to send in the conversation"),
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    ALLOWED_MIME_TYPES = {
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain",
    }
    MAX_FILE_SIZE_MB = 10
    MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"File type '{file.content_type}' is not allowed. "
                f"Accepted types: {', '.join(sorted(ALLOWED_MIME_TYPES))}."
            ),
        )

    # Read to check size (streaming-safe)
    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File is too large. Maximum allowed size is {MAX_FILE_SIZE_MB} MB.",
        )
    # Rewind so the service layer can read it again
    await file.seek(0)

    return await service.upload_file_and_send(conversation_id, file, current_user)


# ─── WebSocket ────────────────────────────────────────────────────────────────


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str,
    db: Session = Depends(get_db),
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
                content = data.get("content", "").strip()

                if not conv_id:
                    await websocket.send_json(
                        {"type": "error", "message": "'conversation_id' is required."}
                    )
                    continue
                if not content:
                    await websocket.send_json(
                        {"type": "error", "message": "Message 'content' cannot be empty."}
                    )
                    continue

                try:
                    service = get_chat_service(db)
                    await service.send_message(
                        conversation_id=uuid.UUID(conv_id),
                        current_user=user,
                        content=content,
                    )
                except ValueError as exc:
                    await websocket.send_json({"type": "error", "message": str(exc)})
                except Exception:
                    await websocket.send_json(
                        {"type": "error", "message": "Failed to send message. Please try again."}
                    )

            elif msg_type == "typing":
                conv_id = data.get("conversation_id")
                if not conv_id:
                    await websocket.send_json(
                        {"type": "error", "message": "'conversation_id' is required for typing events."}
                    )
                    continue
                try:
                    service = get_chat_service(db)
                    conv = service.conversation_repo.get_by_id(uuid.UUID(conv_id))
                    if conv:
                        target_user_id = (
                            conv.owner_id if user.user_id == conv.buyer_id else conv.buyer_id
                        )
                        await manager.broadcast_typing(str(conv_id), user_id, str(target_user_id))
                except Exception:
                    pass  # Typing events are best-effort; don't terminate the connection

            elif msg_type == "mark_seen":
                conv_id = data.get("conversation_id")
                if not conv_id:
                    await websocket.send_json(
                        {"type": "error", "message": "'conversation_id' is required for mark_seen."}
                    )
                    continue
                try:
                    service = get_chat_service(db)
                    await service.mark_messages_as_seen(uuid.UUID(conv_id), user)
                except Exception:
                    await websocket.send_json(
                        {"type": "error", "message": "Failed to mark messages as seen."}
                    )

            elif msg_type is not None:
                await websocket.send_json(
                    {
                        "type": "error",
                        "message": (
                            f"Unknown message type '{msg_type}'. "
                            "Supported types: ping, chat_message, typing, mark_seen."
                        ),
                    }
                )

    except WebSocketDisconnect:
        await manager.disconnect(websocket, user_id)
    except Exception as exc:
        # Unexpected error — notify client then clean up
        try:
            await websocket.send_json(
                {"type": "error", "message": "An unexpected server error occurred."}
            )
        except Exception:
            pass
        await manager.disconnect(websocket, user_id)
