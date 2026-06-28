import os
import uuid
import cloudinary
import cloudinary.uploader
from dotenv import load_dotenv
from fastapi import HTTPException, UploadFile, status

from app.models.chat import Conversation, Message, DealStatus
from app.models.user import User
from app.repositories.chat_repository import ConversationRepository, MessageRepository
from app.repositories.property_repository import PropertyRepository
from app.services.websocket_manager import manager
from app.schema.chat import ConversationListResponse, MessageResponse

load_dotenv()

cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True,
)

MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

class ChatService:
    def __init__(
        self,
        conversation_repo: ConversationRepository,
        message_repo: MessageRepository,
        property_repo: PropertyRepository
    ):
        self.conversation_repo = conversation_repo
        self.message_repo = message_repo
        self.property_repo = property_repo

    def get_user_conversations(self, current_user: User, skip: int = 0, limit: int = 20) -> tuple[list[Conversation], int]:
        return self.conversation_repo.get_by_user(user_id=current_user.user_id, skip=skip, limit=limit)

    def get_or_create_conversation(self, property_id: uuid.UUID, current_user: User) -> Conversation:
        property_data = self.property_repo.get_by_id(property_id)
        if not property_data:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")

        # Owner cannot start a conversation with themselves
        if property_data.owner_id == current_user.user_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Owner cannot start conversation with themselves")

        conv = self.conversation_repo.get_by_property_and_buyer(property_id=property_id, buyer_id=current_user.user_id)
        if conv:
            return conv

        new_conv = Conversation(
            property_id=property_id,
            buyer_id=current_user.user_id,
            owner_id=property_data.owner_id,
            deal_status=DealStatus.OPEN
        )
        return self.conversation_repo.create(new_conv)

    def update_deal_status(self, conversation_id: uuid.UUID, new_status: DealStatus, current_user: User) -> Conversation:
        conv = self.conversation_repo.get_by_id_with_details(conversation_id)
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

        if current_user.user_id not in [conv.buyer_id, conv.owner_id]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a participant")

        self.conversation_repo.update(conv, {"deal_status": new_status})
        return conv

    def get_messages(self, conversation_id: uuid.UUID, current_user: User, skip: int = 0, limit: int = 50) -> tuple[list[Message], int]:
        conv = self.conversation_repo.get_by_id(conversation_id)
        if not conv or current_user.user_id not in [conv.buyer_id, conv.owner_id]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

        return self.message_repo.get_by_conversation(conversation_id, skip=skip, limit=limit)

    async def send_message(self, conversation_id: uuid.UUID, current_user: User, content: str = None, file_url: str = None, file_type: str = None) -> Message:
        if not content and not file_url:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message must have content or a file")

        conv = self.conversation_repo.get_by_id(conversation_id)
        if not conv or current_user.user_id not in [conv.buyer_id, conv.owner_id]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

        msg = Message(
            conversation_id=conversation_id,
            sender_id=current_user.user_id,
            content=content,
            file_url=file_url,
            file_type=file_type,
            is_seen=False
        )
        created_msg = self.message_repo.create(msg)
        
        # update conversation updated_at
        self.conversation_repo.update(conv, {})

        target_user_id = conv.owner_id if current_user.user_id == conv.buyer_id else conv.buyer_id
        
        # Broadcast via WebSockets
        message_data = MessageResponse.model_validate(created_msg).model_dump(mode="json")
        await manager.broadcast_new_message(message_data, str(target_user_id))

        return created_msg

    async def mark_messages_as_seen(self, conversation_id: uuid.UUID, current_user: User):
        conv = self.conversation_repo.get_by_id(conversation_id)
        if not conv or current_user.user_id not in [conv.buyer_id, conv.owner_id]:
            return

        updated_count = self.message_repo.mark_seen(conversation_id, current_user.user_id)
        if updated_count > 0:
            target_user_id = conv.owner_id if current_user.user_id == conv.buyer_id else conv.buyer_id
            await manager.broadcast_seen(str(conversation_id), str(target_user_id))

    async def upload_file_and_send(self, conversation_id: uuid.UUID, file: UploadFile, current_user: User) -> Message:
        contents = await file.read()

        if len(contents) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File exceeds {MAX_FILE_SIZE_MB}MB limit",
            )

        import io
        
        resource_type = "image" if file.content_type.startswith("image/") else "raw"
        
        try:
            result = cloudinary.uploader.upload(
                io.BytesIO(contents),
                folder=f"chat/{conversation_id}",
                resource_type=resource_type,
                format=file.filename.split(".")[-1].lower() if resource_type == "raw" else None
            )
            file_url = result["secure_url"]
            return await self.send_message(
                conversation_id=conversation_id,
                current_user=current_user,
                file_url=file_url,
                file_type=file.content_type
            )
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
