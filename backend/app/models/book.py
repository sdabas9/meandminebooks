import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Integer, Enum, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Theme(str, enum.Enum):
    # Morals
    KINDNESS = "kindness"
    HONESTY = "honesty"
    COURAGE = "courage"
    SHARING = "sharing"
    EMPATHY = "empathy"
    PATIENCE = "patience"
    GRATITUDE = "gratitude"
    RESPECT = "respect"
    # Fun / Adventure
    ADVENTURE = "adventure"
    MYSTERY = "mystery"
    FANTASY = "fantasy"
    SPACE = "space"
    DINOSAURS = "dinosaurs"
    PIRATES = "pirates"
    SUPERHEROES = "superheroes"
    # Educational
    SCIENCE = "science"
    NATURE = "nature"
    ANIMALS = "animals"
    FRIENDSHIP = "friendship"
    CREATIVITY = "creativity"


class BookStatus(str, enum.Enum):
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class Book(Base):
    __tablename__ = "books"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    kid_name: Mapped[str] = mapped_column(String(255), nullable=False)
    kid_age: Mapped[int] = mapped_column(Integer, nullable=False)
    kid_gender: Mapped[str] = mapped_column(String(20), nullable=False, server_default="boy")
    theme: Mapped[Theme] = mapped_column(Enum(Theme), nullable=False)
    setting: Mapped[str | None] = mapped_column(String(255), nullable=True)
    objects: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[BookStatus] = mapped_column(Enum(BookStatus), default=BookStatus.PENDING)
    pdf_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    pipeline_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="books")
    pages = relationship("BookPage", back_populates="book", order_by="BookPage.page_number")
    photos = relationship("KidPhoto", back_populates="book")


class BookPage(Base):
    __tablename__ = "book_pages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("books.id"), nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    story_text: Mapped[str] = mapped_column(Text, nullable=False)
    image_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    book = relationship("Book", back_populates="pages")
