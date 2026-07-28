"""Database models for tickets and messages."""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database.database import Base


class TicketStatus(str, enum.Enum):
    """Enum for ticket status."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class TicketPriority(str, enum.Enum):
    """Enum for ticket priority."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Message(Base):
    """Model for storing chat messages."""
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    user_message = Column(Text, nullable=False)
    ai_response = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Optional: Link to ticket if message resulted in ticket creation
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=True)
    ticket = relationship("Ticket", back_populates="message")

    def __repr__(self):
        return f"<Message(id={self.id}, created_at={self.created_at})>"


class Ticket(Base):
    """Model for storing ticket information."""
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    jira_ticket_id = Column(String(50), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    priority = Column(Enum(TicketPriority), default=TicketPriority.MEDIUM, nullable=False)
    category = Column(String(100), nullable=True)
    status = Column(Enum(TicketStatus), default=TicketStatus.PENDING, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationship back to message
    message = relationship("Message", back_populates="ticket", uselist=False)

    def __repr__(self):
        return f"<Ticket(id={self.id}, jira_id={self.jira_ticket_id}, status={self.status})>"
