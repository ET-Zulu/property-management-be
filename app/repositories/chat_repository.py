import uuid
from typing import Optional, Tuple
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_

from app.models.chat import Conversation, Message

class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db
        
    def get_by_user(self, user_id: uuid.UUID, skip: int = 0, limit: int = 20) -> Tuple[list[Conversation], int]:
        query = self.db.query(Conversation).filter(
            or_(Conversation.buyer_id == user_id, Conversation.owner_id == user_id)
        )
        
        query = query.options(
            joinedload(Conversation.buyer),
            joinedload(Conversation.owner),
            joinedload(Conversation.property)
        )
        
        total = query.count()
        conversations = query.order_by(Conversation.updated_at.desc()).offset(skip).limit(limit).all()
        return conversations, total
        
    def get_by_property_and_buyer(self, property_id: uuid.UUID, buyer_id: uuid.UUID) -> Optional[Conversation]:
        return self.db.query(Conversation).filter(
            Conversation.property_id == property_id,
            Conversation.buyer_id == buyer_id
        ).first()

    def get_by_id(self, conversation_id: uuid.UUID) -> Optional[Conversation]:
        return self.db.query(Conversation).filter(Conversation.conversation_id == conversation_id).options(
            joinedload(Conversation.buyer),
            joinedload(Conversation.owner),
            joinedload(Conversation.property)
        ).first()

    def create(self, conversation: Conversation) -> Conversation:
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def update(self, conversation: Conversation, data: dict) -> Conversation:
        for key, value in data.items():
            setattr(conversation, key, value)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation


class MessageRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_conversation(self, conversation_id: uuid.UUID, skip: int = 0, limit: int = 50) -> Tuple[list[Message], int]:
        query = self.db.query(Message).filter(Message.conversation_id == conversation_id)
        total = query.count()
        messages = query.order_by(Message.created_at.asc()).offset(skip).limit(limit).all()
        return messages, total

    def create(self, message: Message) -> Message:
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def mark_seen(self, conversation_id: uuid.UUID, user_id: uuid.UUID) -> int:
        messages = self.db.query(Message).filter(
            Message.conversation_id == conversation_id,
            Message.sender_id != user_id,
            Message.is_seen == False
        ).all()
        
        if not messages:
            return 0
            
        for msg in messages:
            msg.is_seen = True
            
        self.db.commit()
        return len(messages)
