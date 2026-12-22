from datetime import date, datetime
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    wordbooks: Mapped[list["Wordbook"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class DictEntry(Base):
    __tablename__ = "dict_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    word: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    phonetic_uk: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    phonetic_us: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    meaning_zh: Mapped[str] = mapped_column(Text, nullable=False, default="")
    audio_uk_url: Mapped[str] = mapped_column(Text, nullable=False, default="")
    audio_us_url: Mapped[str] = mapped_column(Text, nullable=False, default="")
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="builtin")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class Wordbook(Base):
    __tablename__ = "wordbooks"
    __table_args__ = (
        CheckConstraint("source_type IN ('photo', 'memo', 'manual', 'cloned')", name="ck_wordbooks_source_type"),
        UniqueConstraint("user_id", "title", name="uq_wordbooks_user_title"),
        Index("idx_wordbooks_user_created", "user_id", "created_at"),
        Index("idx_wordbooks_public", "is_public", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(80), nullable=False)
    source_type: Mapped[str] = mapped_column(String(16), nullable=False, default="memo")
    description: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    owner: Mapped["User"] = relationship(back_populates="wordbooks")
    words: Mapped[list["WordItem"]] = relationship(back_populates="wordbook", cascade="all, delete-orphan")


class WordItem(Base):
    __tablename__ = "word_items"
    __table_args__ = (
        CheckConstraint("mastery_level BETWEEN 0 AND 5", name="ck_word_items_mastery"),
        UniqueConstraint("wordbook_id", "word", name="uq_word_items_book_word"),
        Index("idx_word_items_due", "user_id", "next_review_at"),
        Index("idx_word_items_wrong", "user_id", "wrong_count"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    wordbook_id: Mapped[int] = mapped_column(Integer, ForeignKey("wordbooks.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    word: Mapped[str] = mapped_column(String(64), nullable=False)
    phonetic: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    meaning_zh: Mapped[str] = mapped_column(Text, nullable=False, default="")
    user_note: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    mastery_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    wrong_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    next_review_at: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    wordbook: Mapped["Wordbook"] = relationship(back_populates="words")


class DictationSession(Base):
    __tablename__ = "dictation_sessions"
    __table_args__ = (
        CheckConstraint("mode IN ('typing', 'paper')", name="ck_sessions_mode"),
        Index("idx_sessions_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    wordbook_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("wordbooks.id", ondelete="SET NULL"), nullable=True)
    wordbook_title: Mapped[str] = mapped_column(String(80), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False)
    total_count: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False)
    accuracy: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    records: Mapped[list["DictationRecord"]] = relationship(back_populates="session", cascade="all, delete-orphan")


class DictationRecord(Base):
    __tablename__ = "dictation_records"
    __table_args__ = (
        Index("idx_records_session", "session_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(Integer, ForeignKey("dictation_sessions.id", ondelete="CASCADE"), nullable=False)
    word_item_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("word_items.id", ondelete="SET NULL"), nullable=True)
    expected_word: Mapped[str] = mapped_column(String(64), nullable=False)
    user_input: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    error_diff_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")

    session: Mapped["DictationSession"] = relationship(back_populates="records")


class ImportLog(Base):
    __tablename__ = "import_logs"
    __table_args__ = (
        Index("idx_import_logs_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    username: Mapped[str] = mapped_column(String(32), nullable=False)
    import_type: Mapped[str] = mapped_column(String(24), nullable=False)
    engine_name: Mapped[str] = mapped_column(String(64), nullable=False)
    extracted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    matched_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="success")
    error_message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
