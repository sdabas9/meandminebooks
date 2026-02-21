import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.book import Book, BookStatus
from app.models.kid_photo import KidPhoto
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.book import BookCreate, BookResponse, BookListResponse
from app.services.storage import StorageService

router = APIRouter()


@router.post("/", response_model=BookListResponse, status_code=status.HTTP_201_CREATED)
async def create_book(
    data: BookCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    book = Book(
        user_id=current_user.id,
        kid_name=data.kid_name,
        kid_age=data.kid_age,
        moral=data.moral,
    )
    db.add(book)
    await db.commit()
    await db.refresh(book)
    return book


@router.get("/", response_model=list[BookListResponse])
async def list_books(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Book).where(Book.user_id == current_user.id).order_by(Book.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{book_id}", response_model=BookResponse)
async def get_book(
    book_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Book)
        .where(Book.id == book_id, Book.user_id == current_user.id)
        .options(selectinload(Book.pages))
    )
    book = result.scalar_one_or_none()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.post("/{book_id}/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_book(
    book_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Book).where(Book.id == book_id, Book.user_id == current_user.id)
    )
    book = result.scalar_one_or_none()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if book.status != BookStatus.PENDING:
        raise HTTPException(status_code=400, detail="Book is already being generated or completed")

    photo_result = await db.execute(
        select(KidPhoto).where(KidPhoto.book_id == book_id).limit(1)
    )
    photo = photo_result.scalar_one_or_none()
    if not photo:
        raise HTTPException(status_code=400, detail="Please upload a photo first")

    from app.tasks.generate_book import generate_book_task
    generate_book_task.delay(str(book_id), photo.storage_url)
    return {"message": "Book generation started", "book_id": str(book_id)}


@router.post("/{book_id}/photos", status_code=status.HTTP_201_CREATED)
async def upload_photo(
    book_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Book).where(Book.id == book_id, Book.user_id == current_user.id)
    )
    book = result.scalar_one_or_none()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="File must be JPEG, PNG, or WebP")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File must be under 10MB")

    storage = StorageService()
    url = await storage.upload_file(
        file_content=content,
        filename=file.filename or "photo.jpg",
        content_type=file.content_type,
        folder=f"photos/{book_id}",
    )

    photo = KidPhoto(book_id=book_id, storage_url=url)
    db.add(photo)
    await db.commit()
    await db.refresh(photo)

    return {"id": str(photo.id), "storage_url": photo.storage_url}


@router.get("/{book_id}/status")
async def get_book_status(
    book_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Book).where(Book.id == book_id, Book.user_id == current_user.id)
    )
    book = result.scalar_one_or_none()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return {"status": book.status.value, "pdf_url": book.pdf_url}
