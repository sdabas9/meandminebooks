import os
import random
import string
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from pydantic import BaseModel, Field
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.database import get_db
from app.models.book import Book, BookPage, BookStatus
from app.models.coupon import Coupon
from app.models.kid_photo import KidPhoto
from app.models.user import User
from app.routers.auth import get_current_admin

router = APIRouter(dependencies=[Depends(get_current_admin)])

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "pipeline" / "prompts"
PROMPT_NAMES = [
    "story_writer",
    "story_writer_sensory",
    "story_writer_structured",
    "story_writer_whimsical",
    "story_rewriter",
    "story_editor",
    "character_sheet",
    "art_director",
    "image_generator",
    "image_illustrator",
]


# ── Config schemas ──────────────────────────────────────────────────────────

class ModelConfigResponse(BaseModel):
    story_model_provider: str
    openai_story_model: str
    anthropic_story_model: str
    vision_model_provider: str
    google_vision_model: str
    image_model_provider: str
    google_image_model: str
    google_nano_banana_image_model: str
    openai_image_model: str
    generator_style_reference_url: str
    style_reference_url: str
    story_writer_style: str
    test_image_limit: int
    debug_pdf: bool


class ModelConfigUpdate(BaseModel):
    story_model_provider: str | None = None
    openai_story_model: str | None = None
    anthropic_story_model: str | None = None
    vision_model_provider: str | None = None
    google_vision_model: str | None = None
    image_model_provider: str | None = None
    google_image_model: str | None = None
    google_nano_banana_image_model: str | None = None
    openai_image_model: str | None = None
    generator_style_reference_url: str | None = None
    style_reference_url: str | None = None
    story_writer_style: str | None = None
    test_image_limit: int | None = None
    debug_pdf: bool | None = None


# ── Admin book / user response schemas ──────────────────────────────────────

class AdminBookResponse(BaseModel):
    id: uuid.UUID
    kid_name: str
    kid_age: int
    theme: str
    status: str
    pdf_url: str | None
    pipeline_state: dict | None
    created_at: str
    user_email: str

    model_config = {"from_attributes": True}


class AdminUserResponse(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    is_admin: bool
    created_at: str
    book_count: int

    model_config = {"from_attributes": True}


class CouponGenerateRequest(BaseModel):
    count: int = Field(ge=1, le=100)


class CouponResponse(BaseModel):
    id: uuid.UUID
    code: str
    used: bool
    used_by: uuid.UUID | None
    book_id: uuid.UUID | None
    created_at: datetime
    used_at: datetime | None

    model_config = {"from_attributes": True}


class PromptUpdateBody(BaseModel):
    content: str


# ── Config endpoints ────────────────────────────────────────────────────────

@router.get("/config", response_model=ModelConfigResponse)
async def get_config():
    return ModelConfigResponse(
        story_model_provider=settings.story_model_provider,
        openai_story_model=settings.openai_story_model,
        anthropic_story_model=settings.anthropic_story_model,
        vision_model_provider=settings.vision_model_provider,
        google_vision_model=settings.google_vision_model,
        image_model_provider=settings.image_model_provider,
        google_image_model=settings.google_image_model,
        google_nano_banana_image_model=settings.google_nano_banana_image_model,
        openai_image_model=settings.openai_image_model,
        generator_style_reference_url=settings.generator_style_reference_url,
        style_reference_url=settings.style_reference_url,
        story_writer_style=settings.story_writer_style,
        test_image_limit=settings.test_image_limit,
        debug_pdf=settings.debug_pdf,
    )


@router.put("/config", response_model=ModelConfigResponse)
async def update_config(data: ModelConfigUpdate):
    updates: dict[str, str] = {}
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(settings, field, value)
        updates[field.upper()] = str(value)

    if updates:
        env_path = Path(__file__).resolve().parent.parent.parent / ".env"
        existing: dict[str, str] = {}
        if env_path.exists():
            for line in env_path.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    existing[k.strip()] = v.strip()
        existing.update(updates)
        env_path.write_text(
            "\n".join(f"{k}={v}" for k, v in existing.items()) + "\n"
        )

    return await get_config()


# ── Style reference endpoint ────────────────────────────────────────────────

@router.post("/style-reference")
async def upload_style_reference(file: UploadFile = File(...)):
    """Upload a style reference image used for all book image generation."""
    allowed = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, or WebP images allowed")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    from app.services.storage import StorageService
    storage = StorageService()
    url = await storage.upload_file(
        file_content=content,
        filename=file.filename or "style_reference.png",
        content_type=file.content_type,
        folder="config",
    )

    # Persist to settings and .env
    settings.style_reference_url = url
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    existing: dict[str, str] = {}
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                existing[k.strip()] = v.strip()
    existing["STYLE_REFERENCE_URL"] = url
    env_path.write_text("\n".join(f"{k}={v}" for k, v in existing.items()) + "\n")

    return {"style_reference_url": url}


@router.post("/generator-style-reference")
async def upload_generator_style_reference(file: UploadFile = File(...)):
    """Upload a style reference image used by the image generator (step 1)."""
    allowed = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, or WebP images allowed")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    from app.services.storage import StorageService
    storage = StorageService()
    url = await storage.upload_file(
        file_content=content,
        filename=file.filename or "generator_style_reference.png",
        content_type=file.content_type,
        folder="config",
    )

    # Persist to settings and .env
    settings.generator_style_reference_url = url
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    existing: dict[str, str] = {}
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                existing[k.strip()] = v.strip()
    existing["GENERATOR_STYLE_REFERENCE_URL"] = url
    env_path.write_text("\n".join(f"{k}={v}" for k, v in existing.items()) + "\n")

    return {"generator_style_reference_url": url}


# ── Book endpoints ──────────────────────────────────────────────────────────

@router.get("/books")
async def list_books(
    status_filter: BookStatus | None = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    query = select(Book, User.email).join(User, Book.user_id == User.id)
    if status_filter:
        query = query.where(Book.status == status_filter)
    query = query.order_by(Book.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    rows = result.all()
    return [
        AdminBookResponse(
            id=book.id,
            kid_name=book.kid_name,
            kid_age=book.kid_age,
            theme=book.theme.value,
            status=book.status.value,
            pdf_url=book.pdf_url,
            pipeline_state=book.pipeline_state,
            created_at=book.created_at.isoformat(),
            user_email=email,
        )
        for book, email in rows
    ]


@router.get("/books/{book_id}")
async def get_book(book_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Book, User.email)
        .join(User, Book.user_id == User.id)
        .where(Book.id == book_id)
        .options(selectinload(Book.pages))
    )
    row = result.first()
    if not row:
        raise HTTPException(status_code=404, detail="Book not found")
    book, email = row
    return {
        "id": str(book.id),
        "kid_name": book.kid_name,
        "kid_age": book.kid_age,
        "theme": book.theme.value,
        "status": book.status.value,
        "pdf_url": book.pdf_url,
        "pipeline_state": book.pipeline_state,
        "created_at": book.created_at.isoformat(),
        "user_email": email,
        "pages": [
            {
                "id": str(p.id),
                "page_number": p.page_number,
                "story_text": p.story_text,
                "image_prompt": p.image_prompt,
                "image_url": p.image_url,
            }
            for p in book.pages
        ],
    }


@router.post("/books/{book_id}/retry")
async def retry_book(book_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Book).where(Book.id == book_id))
    book = result.scalar_one_or_none()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if book.status != BookStatus.FAILED:
        raise HTTPException(status_code=400, detail="Only failed books can be retried")

    photo_result = await db.execute(
        select(KidPhoto).where(KidPhoto.book_id == book_id).limit(1)
    )
    photo = photo_result.scalar_one_or_none()
    if not photo:
        raise HTTPException(status_code=400, detail="No photo found for this book")

    book.status = BookStatus.PENDING
    book.pipeline_state = None
    await db.commit()

    from app.tasks.generate_book import generate_book_task
    generate_book_task.delay(str(book_id), photo.storage_url)
    return {"message": "Book generation restarted", "book_id": str(book_id)}


@router.delete("/books/{book_id}")
async def delete_book(book_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Book).where(Book.id == book_id))
    book = result.scalar_one_or_none()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    await db.execute(delete(BookPage).where(BookPage.book_id == book_id))
    await db.execute(delete(KidPhoto).where(KidPhoto.book_id == book_id))
    await db.delete(book)
    await db.commit()
    return {"message": "Book deleted"}


# ── Prompt endpoints ────────────────────────────────────────────────────────

@router.get("/prompts")
async def list_prompts():
    prompts: dict[str, str] = {}
    for name in PROMPT_NAMES:
        path = PROMPTS_DIR / f"{name}.md"
        if path.exists():
            prompts[name] = path.read_text()
        else:
            prompts[name] = ""
    return prompts


@router.put("/prompts/{name}")
async def update_prompt(name: str, body: PromptUpdateBody):
    if name not in PROMPT_NAMES:
        raise HTTPException(status_code=400, detail=f"Unknown prompt: {name}")
    path = PROMPTS_DIR / f"{name}.md"
    path.write_text(body.content)
    return {"message": f"Prompt '{name}' updated"}


# ── Coupon endpoints ────────────────────────────────────────────────────

@router.post("/coupons", response_model=list[CouponResponse], status_code=201)
async def generate_coupons(
    data: CouponGenerateRequest,
    db: AsyncSession = Depends(get_db),
):
    chars = string.ascii_uppercase + string.digits
    # Fetch existing codes to avoid collisions
    result = await db.execute(select(Coupon.code))
    existing_codes = set(result.scalars().all())

    coupons: list[Coupon] = []
    for _ in range(data.count):
        while True:
            code = "".join(random.choices(chars, k=6))
            if code not in existing_codes:
                existing_codes.add(code)
                break
        coupon = Coupon(code=code)
        db.add(coupon)
        coupons.append(coupon)

    await db.commit()
    for c in coupons:
        await db.refresh(c)
    return coupons


@router.get("/coupons", response_model=list[CouponResponse])
async def list_coupons(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Coupon).order_by(Coupon.created_at.desc()))
    return result.scalars().all()


@router.delete("/coupons/{coupon_id}")
async def delete_coupon(coupon_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Coupon).where(Coupon.id == coupon_id))
    coupon = result.scalar_one_or_none()
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
    if coupon.used:
        raise HTTPException(status_code=400, detail="Cannot delete a used coupon")
    await db.delete(coupon)
    await db.commit()
    return {"message": "Coupon deleted"}


# ── User endpoints ──────────────────────────────────────────────────────────

@router.get("/users")
async def list_users(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(User, func.count(Book.id).label("book_count"))
        .outerjoin(Book, User.id == Book.user_id)
        .group_by(User.id)
        .order_by(User.created_at.desc())
    )
    rows = result.all()
    return [
        AdminUserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            is_admin=user.is_admin,
            created_at=user.created_at.isoformat(),
            book_count=count,
        )
        for user, count in rows
    ]
