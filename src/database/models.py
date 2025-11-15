"""Database models for the application."""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pydantic import BaseModel, Field

from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


# SQLAlchemy Models
class User(Base):
    """User model representing a WhatsApp user."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    whatsapp_id = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=True)
    phone_number = Column(String(20), nullable=False)
    email = Column(String(255), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    events = relationship("Event", back_populates="user", cascade="all, delete-orphan")
    calendar_connections = relationship(
        "CalendarConnection", back_populates="user", cascade="all, delete-orphan"
    )


class Event(Base):
    """Event model representing a calendar event."""

    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    location = Column(String(255), nullable=True)
    outlook_event_id = Column(String(255), nullable=True, unique=True, index=True)
    reminder_sent = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    user = relationship("User", back_populates="events")


class CalendarConnection(Base):
    """Calendar connection model for OAuth tokens."""

    __tablename__ = "calendar_connections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    provider = Column(String(50), nullable=False)  # 'outlook', 'google', etc.
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    user = relationship("User", back_populates="calendar_connections")


# Pydantic Models for API
class UserCreate(BaseModel):
    """Pydantic model for creating a user."""

    whatsapp_id: str = Field(..., min_length=1, max_length=50)
    name: Optional[str] = Field(None, max_length=255)
    phone_number: str = Field(..., min_length=1, max_length=20)


class UserResponse(BaseModel):
    """Pydantic model for user response."""

    id: int
    whatsapp_id: str
    name: Optional[str]
    phone_number: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EventCreate(BaseModel):
    """Pydantic model for creating an event."""

    user_id: int
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    start_time: datetime
    end_time: datetime
    location: Optional[str] = Field(None, max_length=255)
    outlook_event_id: Optional[str] = Field(None, max_length=255)


class EventResponse(BaseModel):
    """Pydantic model for event response."""

    id: int
    user_id: int
    title: str
    description: Optional[str]
    start_time: datetime
    end_time: datetime
    location: Optional[str]
    outlook_event_id: Optional[str]
    reminder_sent: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CalendarConnectionCreate(BaseModel):
    """Pydantic model for creating a calendar connection."""

    user_id: int
    provider: str = Field(..., min_length=1, max_length=50)
    access_token: str = Field(..., min_length=1)
    refresh_token: Optional[str] = None
    expires_at: Optional[datetime] = None


class CalendarConnectionResponse(BaseModel):
    """Pydantic model for calendar connection response."""

    id: int
    user_id: int
    provider: str
    expires_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

