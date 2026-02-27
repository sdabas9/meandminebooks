import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.book import BookStatus, Theme


class BookCreate(BaseModel):
    kid_name: str
    kid_age: int
    kid_gender: str = "boy"
    theme: Theme
    setting: str | None = None
    objects: str | None = None
    coupon_code: str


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
    kid_gender: str
    theme: Theme
    setting: str | None
    objects: str | None
    status: BookStatus
    pdf_url: str | None
    created_at: datetime
    pages: list[BookPageResponse] = []

    model_config = {"from_attributes": True}


class BookListResponse(BaseModel):
    id: uuid.UUID
    kid_name: str
    kid_age: int
    kid_gender: str
    theme: Theme
    status: BookStatus
    created_at: datetime

    model_config = {"from_attributes": True}
