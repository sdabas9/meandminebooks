import pytest
from sqlalchemy import select

from app.models.user import User
from app.models.book import Book, BookStatus, Theme
from app.models.kid_photo import KidPhoto


@pytest.mark.asyncio
async def test_create_user(db_session):
    user = User(email="test@example.com", name="Test User", password_hash="hashed")
    db_session.add(user)
    await db_session.commit()

    result = await db_session.execute(select(User).where(User.email == "test@example.com"))
    saved = result.scalar_one()
    assert saved.name == "Test User"


@pytest.mark.asyncio
async def test_create_book_with_pages(db_session):
    user = User(email="parent@example.com", name="Parent", password_hash="hashed")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    book = Book(
        user_id=user.id,
        kid_name="Luna",
        kid_age=5,
        theme=Theme.KINDNESS,
        status=BookStatus.PENDING,
    )
    db_session.add(book)
    await db_session.commit()
    await db_session.refresh(book)

    assert book.status == BookStatus.PENDING
    assert book.kid_name == "Luna"
    assert book.user_id == user.id
