import uuid
from sqlalchemy import Column, String, ForeignKey, Boolean, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base

class Message(Base):
    __tablename__ = "messages"
    
    message_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    auction_id = Column(UUID(as_uuid=True), ForeignKey("auctions.auction_id", ondelete="CASCADE"), nullable=False)
    sender_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False)
    receiver_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False)
    
    # Encrypted content (AES-256)
    content_encrypted = Column(Text, nullable=False)
    content_iv = Column(String(32), nullable=False)
    
    is_read = Column(Boolean, default=False, nullable=False)
    sent_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    auction = relationship("Auction", back_populates="messages")
    sender = relationship("User", foreign_keys=[sender_id], backref="sent_messages")
    receiver = relationship("User", foreign_keys=[receiver_id], backref="received_messages")
    
    def __repr__(self):
        return f"<Message {self.message_id} from {self.sender_id}>"
