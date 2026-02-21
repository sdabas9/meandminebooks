import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.book import BookStatus, Moral


class BookCreate(BaseModel):
    kid_name: str
    kid_age: int
    moral: Moral


class BookPageResponse(BaseModel):
    id: uuid.UUID
    page_number: int
    story_text: str
    image_prompt: str | None
    image_url: str | None

    model_config = {"from_attributes": True}


class BookResponse(BaseModel):
    id: uuid.UUID
    kid_name: str
    kid_age: int
    moral: Moral
    status: BookStatus
    pdf_url: str | None
    created_at: datetime
    pages: list[BookPageResponse] = []

    model_config = {"from_attributes": True}


class BookListResponse(BaseModel):
    id: uuid.UUID
    kid_name: str
    kid_age: int
    moral: Moral
    status: BookStatus
    created_at: datetime

    model_config = {"from_attributes": True}
