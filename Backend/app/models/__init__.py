"""
SQLAlchemy models cho hệ thống - PostgreSQL ONLY

CRITICAL: These models use PostgreSQL-specific features:
- JSONB type for JSON data with indexing
- VECTOR type from pgvector extension for embeddings
- Full-text search capabilities (to_tsvector)
- Advanced JSONB operators (?|, ->, ->>)

SQLite is NOT supported and will NOT work.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    BigInteger, String, Boolean, DateTime, Text, DECIMAL, 
    Date, Integer, CHAR, Index, ForeignKey, CheckConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class User(Base):
    """Bảng người dùng"""
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    prefs: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default={"language": "vi", "theme": "light", "auto_categorize": True}
    )
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now()
    )
    last_active_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    auth: Mapped["UserAuth"] = relationship("UserAuth", back_populates="user", uselist=False)
    notes: Mapped[list["Note"]] = relationship("Note", back_populates="user")
    tags: Mapped[list["Tag"]] = relationship("Tag", back_populates="user")
    chat_sessions: Mapped[list["ChatSession"]] = relationship("ChatSession", back_populates="user")
    ai_insights: Mapped[list["AIInsight"]] = relationship("AIInsight", back_populates="user")
    
    # Indexes
    __table_args__ = (
        Index("idx_users_active", "last_active_utc"),
        Index("idx_users_created", "created_utc"),
    )


class UserAuth(Base):
    """Bảng xác thực người dùng"""
    __tablename__ = "user_auth"
    
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )
    pwd_hash: Mapped[str] = mapped_column(String(72), nullable=False)
    current_refresh_token: Mapped[str | None] = mapped_column(String(256), nullable=True)
    token_expiry_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pwd_changed_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    
    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="auth")
    
    # Indexes
    __table_args__ = (
        Index("idx_auth_token", "current_refresh_token"),
        Index("idx_auth_expiry", "token_expiry_utc"),
    )


class Note(Base):
    """Bảng ghi chú - CORE với đa nguồn dữ liệu"""
    __tablename__ = "notes"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    
    # Content - Đa nguồn
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)  # HTML từ React Quill
    clean_text_content: Mapped[str | None] = mapped_column(Text, nullable=True)  # Text thuần
    note_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="text"
    )
    image_filename: Mapped[str | None] = mapped_column(String(100), nullable=True)
    
    # Image Metadata & OCR
    ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    ocr_confidence: Mapped[float | None] = mapped_column(DECIMAL(3, 2), nullable=True)
    image_metadata: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    
    # AI Processing
    extracted_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    extraction_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending"
    )
    ai_model_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    
    # Search Optimization
    # search_content được tạo bởi trigger trong database
    # Embedding: Dynamic dimension, normalized tại runtime (768 cho Ollama, 1536 cho OpenAI, etc.)
    embedding: Mapped[list[float] | None] = mapped_column(
        JSONB, nullable=True, comment="Dynamic dimension embedding stored as JSONB array"
    )
    
    # Metadata
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now()
    )
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notes")
    tags: Mapped[list["Tag"]] = relationship(
        "Tag",
        secondary="note_tags",
        back_populates="notes",
        lazy="selectin"  # Eager load to avoid MissingGreenlet in async serialization
    )
    events: Mapped[list["NoteEvent"]] = relationship("NoteEvent", back_populates="note")
    finance: Mapped["NoteFinance | None"] = relationship("NoteFinance", back_populates="note", uselist=False)
    
    # Constraints & Indexes
    __table_args__ = (
        CheckConstraint(
            "note_type IN ('text', 'image', 'mixed')",
            name="check_note_type"
        ),
        CheckConstraint(
            "extraction_status IN ('pending', 'processing', 'completed', 'failed')",
            name="check_extraction_status"
        ),
        Index("idx_notes_user_created", "user_id", "created_utc"),
        Index("idx_notes_user_updated", "user_id", "updated_utc"),
        Index("idx_notes_pinned", "user_id", "is_pinned", "updated_utc"),
        Index("idx_notes_archived", "user_id", "is_archived", "updated_utc"),
        Index("idx_notes_ocr_confidence", "ocr_confidence"),
        # Full-text search index được tạo trong migration/trigger
        # Index cho vector search được tạo trong migration (ivfflat)
    )


class Tag(Base):
    """Bảng thẻ"""
    __tablename__ = "tags"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    name: Mapped[str] = mapped_column(String(30), nullable=False)
    color: Mapped[str] = mapped_column(CHAR(7), nullable=False, default="#3366FF")
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="tags")
    notes: Mapped[list["Note"]] = relationship(
        "Note",
        secondary="note_tags",
        back_populates="tags",
        lazy="selectin"
    )
    
    # Constraints & Indexes
    __table_args__ = (
        Index("idx_tags_user", "user_id"),
        Index("idx_tags_user_name", "user_id", "name", unique=True),
    )


class NoteTag(Base):
    """Bảng quan hệ Note - Tag"""
    __tablename__ = "note_tags"
    
    note_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("notes.id", ondelete="CASCADE"),
        primary_key=True
    )
    tag_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True
    )
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_note_tags_tag", "tag_id"),
    )


class NoteEvent(Base):
    """Bảng sự kiện & nhắc nhở"""
    __tablename__ = "note_events"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    note_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("notes.id", ondelete="CASCADE"),
        nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    event_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_triggered: Mapped[bool] = mapped_column(Boolean, default=False)
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    
    # Relationship
    note: Mapped["Note"] = relationship("Note", back_populates="events")
    
    # Constraints & Indexes
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('reminder', 'deadline', 'follow_up')",
            name="check_event_type"
        ),
        Index("idx_events_time", "event_utc", "is_triggered"),
        Index("idx_events_note", "note_id"),
    )


class NoteFinance(Base):
    """Bảng dữ liệu tài chính"""
    __tablename__ = "note_finance"
    
    note_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("notes.id", ondelete="CASCADE"),
        primary_key=True
    )
    amount: Mapped[float] = mapped_column(DECIMAL(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="VND")
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    is_income: Mapped[bool] = mapped_column(Boolean, nullable=False)
    transaction_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    
    # Relationship
    note: Mapped["Note"] = relationship("Note", back_populates="finance")
    
    # Indexes
    __table_args__ = (
        Index("idx_finance_date", "transaction_date"),
        Index("idx_finance_category", "category"),
    )


class ChatSession(Base):
    """Bảng phiên chat"""
    __tablename__ = "chat_sessions"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now()
    )
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="chat_sessions")
    messages: Mapped[list["ChatMessage"]] = relationship("ChatMessage", back_populates="session")
    
    # Indexes
    __table_args__ = (
        Index("idx_chat_sessions_user", "user_id", "created_utc"),
    )


class ChatMessage(Base):
    """Bảng tin nhắn chat"""
    __tablename__ = "chat_messages"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    notes_used: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    
    # Relationship
    session: Mapped["ChatSession"] = relationship("ChatSession", back_populates="messages")
    
    # Constraints & Indexes
    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'assistant', 'system')",
            name="check_message_role"
        ),
        Index("idx_chat_messages_session", "session_id", "created_utc"),
    )


class AIInsight(Base):
    """Bảng AI insights"""
    __tablename__ = "ai_insights"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    note_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("notes.id", ondelete="CASCADE"),
        nullable=True
    )
    insight_type: Mapped[str] = mapped_column(String(20), nullable=False)
    insight_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    expiry_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="ai_insights")
    
    # Constraints & Indexes
    __table_args__ = (
        CheckConstraint(
            "insight_type IN ('finance', 'reminder', 'summary', 'trend')",
            name="check_insight_type"
        ),
        Index("idx_insights_user_type", "user_id", "insight_type", "created_utc"),
        Index("idx_insights_expiry", "expiry_utc"),
    )


class Reminder(Base):
    """Bảng nhắc nhở tự động từ note events"""
    __tablename__ = "reminders"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    note_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("notes.id", ondelete="CASCADE"),
        nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    
    # Thông tin nhắc nhở
    reminder_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notification_type: Mapped[str] = mapped_column(String(20), nullable=False)  # 'before_hours', 'exact_time'
    hours_before: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 4 hoặc 5 nếu type = before_hours
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    
    # Trạng thái
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")  # pending, sent, cancelled, snoozed
    is_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Metadata
    original_event_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # Giờ gốc của sự kiện
    snooze_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # Nếu user snooze
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now()
    )
    
    # Relationships
    note: Mapped["Note"] = relationship("Note", foreign_keys=[note_id])
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    
    # Constraints & Indexes
    __table_args__ = (
        CheckConstraint(
            "notification_type IN ('before_hours', 'exact_time')",
            name="check_reminder_notification_type"
        ),
        CheckConstraint(
            "status IN ('pending', 'sent', 'cancelled', 'snoozed')",
            name="check_reminder_status"
        ),
        Index("idx_reminders_time_status", "reminder_time", "status"),  # Cho background worker query
        Index("idx_reminders_user", "user_id", "status", "reminder_time"),
        Index("idx_reminders_note", "note_id"),
        Index("idx_reminders_pending", "status", "reminder_time"),  # Tối ưu cho WHERE status='pending' AND reminder_time <= now
    )
