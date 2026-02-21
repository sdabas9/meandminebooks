# meandminebooks Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a web app where parents upload a kid's photo, pick a moral, and receive a 15-20 page AI-generated personalized children's book.

**Architecture:** Next.js 15 frontend communicates via REST API with a Python FastAPI backend. Book generation runs as a Celery background job orchestrated by a LangGraph pipeline (Story Writer → Story Editor → Art Director → Image Generator → Art Critic → PDF Composer). Claude API writes the story, OpenAI gpt-image-1 generates illustrations.

**Tech Stack:** Next.js 15, Tailwind CSS, shadcn/ui, FastAPI, PostgreSQL (Neon), Redis + Celery, LangGraph, Claude API, OpenAI gpt-image-1, WeasyPrint, S3

---

## Project Structure

```
mamb/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── book.py
│   │   │   └── kid_photo.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   └── book.py
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── books.py
│   │   │   └── health.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   └── storage.py
│   │   ├── pipeline/
│   │   │   ├── __init__.py
│   │   │   ├── graph.py
│   │   │   ├── state.py
│   │   │   └── nodes/
│   │   │       ├── __init__.py
│   │   │       ├── story_writer.py
│   │   │       ├── story_editor.py
│   │   │       ├── art_director.py
│   │   │       ├── image_generator.py
│   │   │       ├── art_critic.py
│   │   │       └── pdf_composer.py
│   │   └── tasks/
│   │       ├── __init__.py
│   │       └── generate_book.py
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   ├── test_books.py
│   │   ├── test_pipeline_nodes.py
│   │   ├── test_pipeline_graph.py
│   │   └── test_storage.py
│   ├── alembic/
│   │   └── versions/
│   ├── alembic.ini
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx
│   │   │   ├── login/
│   │   │   │   └── page.tsx
│   │   │   ├── signup/
│   │   │   │   └── page.tsx
│   │   │   ├── create/
│   │   │   │   └── page.tsx
│   │   │   ├── books/
│   │   │   │   ├── page.tsx
│   │   │   │   └── [id]/
│   │   │   │       └── page.tsx
│   │   │   └── api/
│   │   │       └── auth/
│   │   │           └── [...nextauth]/
│   │   │               └── route.ts
│   │   ├── components/
│   │   │   ├── ui/ (shadcn)
│   │   │   ├── navbar.tsx
│   │   │   ├── photo-upload.tsx
│   │   │   ├── moral-picker.tsx
│   │   │   ├── book-progress.tsx
│   │   │   └── book-viewer.tsx
│   │   ├── lib/
│   │   │   ├── api.ts
│   │   │   └── auth.ts
│   │   └── types/
│   │       └── index.ts
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── next.config.ts
│   └── .env.local.example
├── docker-compose.yml
└── docs/plans/
```

---

## Task 1: Backend Scaffolding

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/config.py`
- Create: `backend/.env.example`

**Step 1: Create requirements.txt**

```txt
fastapi==0.128.0
uvicorn[standard]==0.34.0
sqlalchemy[asyncio]==2.0.36
asyncpg==0.30.0
alembic==1.14.1
pydantic==2.10.4
pydantic-settings==2.7.1
python-jose[cryptography]==3.3.0
pwdlib[argon2]==0.2.1
python-multipart==0.0.20
boto3==1.36.7
celery[redis]==5.4.0
redis==5.2.1
langgraph==0.2.74
anthropic==0.43.0
openai==1.59.0
weasyprint==63.1
httpx==0.28.1
pytest==8.3.4
pytest-asyncio==0.25.0
pytest-httpx==0.35.0
```

**Step 2: Create config.py**

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/mamb"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    s3_bucket: str = "meandminebooks"

    anthropic_api_key: str = ""
    openai_api_key: str = ""

    class Config:
        env_file = ".env"


settings = Settings()
```

**Step 3: Create main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, books, health

app = FastAPI(title="meandminebooks API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(books.router, prefix="/books", tags=["books"])
```

**Step 4: Create health router**

Create `backend/app/routers/__init__.py` (empty) and `backend/app/routers/health.py`:

```python
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Step 5: Create .env.example**

```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/mamb
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=change-me-in-production
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
S3_BUCKET=meandminebooks
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
```

**Step 6: Create __init__.py files**

Create empty `__init__.py` in: `backend/app/`, `backend/app/routers/`, `backend/app/models/`, `backend/app/schemas/`, `backend/app/services/`, `backend/app/pipeline/`, `backend/app/pipeline/nodes/`, `backend/app/tasks/`, `backend/tests/`

**Step 7: Install dependencies and verify server starts**

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# Verify: GET http://localhost:8000/health returns {"status": "ok"}
```

**Step 8: Commit**

```bash
git add backend/
git commit -m "feat: scaffold backend with FastAPI, config, and health endpoint"
```

---

## Task 2: Database Models + Migrations

**Files:**
- Create: `backend/app/database.py`
- Create: `backend/app/models/user.py`
- Create: `backend/app/models/book.py`
- Create: `backend/app/models/kid_photo.py`
- Create: `backend/app/models/__init__.py`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`

**Step 1: Write the test**

Create `backend/tests/conftest.py`:

```python
import asyncio
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestSessionLocal() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
```

Add `aiosqlite==0.20.0` to `requirements.txt` for test DB.

Create `backend/tests/test_models.py`:

```python
import pytest
from sqlalchemy import select

from app.models.user import User
from app.models.book import Book, BookStatus, Moral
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
        moral=Moral.KINDNESS,
        status=BookStatus.PENDING,
    )
    db_session.add(book)
    await db_session.commit()
    await db_session.refresh(book)

    assert book.status == BookStatus.PENDING
    assert book.kid_name == "Luna"
    assert book.user_id == user.id
```

**Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/test_models.py -v
# Expected: FAIL — models don't exist yet
```

**Step 3: Write database.py**

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

engine = create_async_engine(settings.database_url, echo=False)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with SessionLocal() as session:
        yield session
```

**Step 4: Write user model**

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    books = relationship("Book", back_populates="user")
```

**Step 5: Write book model**

```python
import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Integer, Enum, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Moral(str, enum.Enum):
    KINDNESS = "kindness"
    HONESTY = "honesty"
    COURAGE = "courage"
    SHARING = "sharing"
    EMPATHY = "empathy"
    PATIENCE = "patience"
    GRATITUDE = "gratitude"
    RESPECT = "respect"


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
    moral: Mapped[Moral] = mapped_column(Enum(Moral), nullable=False)
    status: Mapped[BookStatus] = mapped_column(Enum(BookStatus), default=BookStatus.PENDING)
    pdf_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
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
```

**Step 6: Write kid_photo model**

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class KidPhoto(Base):
    __tablename__ = "kid_photos"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("books.id"), nullable=False)
    storage_url: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    book = relationship("Book", back_populates="photos")
```

**Step 7: Update models/__init__.py**

```python
from app.models.user import User
from app.models.book import Book, BookPage, BookStatus, Moral
from app.models.kid_photo import KidPhoto

__all__ = ["User", "Book", "BookPage", "BookStatus", "Moral", "KidPhoto"]
```

**Step 8: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/test_models.py -v
# Expected: PASS
```

**Step 9: Set up Alembic for migrations**

```bash
cd backend && alembic init alembic
```

Edit `alembic/env.py` to use async engine and import models. Edit `alembic.ini` to set `sqlalchemy.url`.

```bash
alembic revision --autogenerate -m "initial tables"
alembic upgrade head
```

**Step 10: Commit**

```bash
git add backend/
git commit -m "feat: add database models for users, books, pages, and photos"
```

---

## Task 3: Auth Service + Endpoints

**Files:**
- Create: `backend/app/schemas/user.py`
- Create: `backend/app/services/auth.py`
- Create: `backend/app/routers/auth.py`
- Test: `backend/tests/test_auth.py`

**Step 1: Write the failing test**

Create `backend/tests/test_auth.py`:

```python
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_signup():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/auth/signup", json={
            "email": "parent@example.com",
            "name": "Test Parent",
            "password": "securepass123",
        })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "parent@example.com"
    assert "id" in data


@pytest.mark.asyncio
async def test_login():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # signup first
        await client.post("/auth/signup", json={
            "email": "login@example.com",
            "name": "Login User",
            "password": "securepass123",
        })
        # login
        resp = await client.post("/auth/login", json={
            "email": "login@example.com",
            "password": "securepass123",
        })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post("/auth/signup", json={
            "email": "wrong@example.com",
            "name": "Wrong Pass",
            "password": "securepass123",
        })
        resp = await client.post("/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword",
        })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post("/auth/signup", json={
            "email": "me@example.com",
            "name": "Me User",
            "password": "securepass123",
        })
        login_resp = await client.post("/auth/login", json={
            "email": "me@example.com",
            "password": "securepass123",
        })
        token = login_resp.json()["access_token"]
        resp = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "me@example.com"
```

**Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/test_auth.py -v
# Expected: FAIL — schemas/services/routers don't exist
```

**Step 3: Create schemas/user.py**

```python
import uuid
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    name: str
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    name: str

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
```

Add `pydantic[email]==2.10.4` to requirements.txt (or `email-validator`).

**Step 4: Create services/auth.py**

```python
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()
```

**Step 5: Create routers/auth.py**

```python
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token
from app.services.auth import (
    create_access_token,
    decode_access_token,
    get_user_by_email,
    hash_password,
    verify_password,
)

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    from sqlalchemy import select
    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(data: UserCreate, db: AsyncSession = Depends(get_db)):
    existing = await get_user_by_email(db, data.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        email=data.email,
        name=data.name,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=Token)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    user = await get_user_by_email(db, data.email)
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token(data={"sub": str(user.id)})
    return Token(access_token=token)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
```

**Step 6: Override DB dependency for tests**

Update `backend/tests/conftest.py` to override the `get_db` dependency:

```python
import asyncio
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"
engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db
```

**Step 7: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/test_auth.py -v
# Expected: PASS (all 4 tests)
```

**Step 8: Commit**

```bash
git add backend/
git commit -m "feat: add auth system with signup, login, JWT, and /me endpoint"
```

---

## Task 4: S3 Storage Service

**Files:**
- Create: `backend/app/services/storage.py`
- Test: `backend/tests/test_storage.py`

**Step 1: Write the failing test**

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.storage import StorageService


@pytest.mark.asyncio
async def test_upload_file():
    mock_s3 = MagicMock()
    mock_s3.upload_fileobj = MagicMock()

    with patch("app.services.storage.boto3") as mock_boto:
        mock_boto.client.return_value = mock_s3
        service = StorageService()
        url = await service.upload_file(
            file_content=b"fake image bytes",
            filename="kid.jpg",
            content_type="image/jpeg",
            folder="photos",
        )

    assert "photos/" in url
    assert url.endswith(".jpg")
    mock_s3.upload_fileobj.assert_called_once()
```

**Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/test_storage.py -v
# Expected: FAIL — StorageService doesn't exist
```

**Step 3: Write storage service**

```python
import io
import uuid

import boto3

from app.config import settings


class StorageService:
    def __init__(self):
        self.s3 = boto3.client(
            "s3",
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_region,
        )
        self.bucket = settings.s3_bucket

    async def upload_file(
        self,
        file_content: bytes,
        filename: str,
        content_type: str,
        folder: str = "uploads",
    ) -> str:
        ext = filename.rsplit(".", 1)[-1] if "." in filename else "jpg"
        key = f"{folder}/{uuid.uuid4()}.{ext}"
        self.s3.upload_fileobj(
            io.BytesIO(file_content),
            self.bucket,
            key,
            ExtraArgs={"ContentType": content_type},
        )
        return f"https://{self.bucket}.s3.{settings.aws_region}.amazonaws.com/{key}"

    async def download_file(self, url: str) -> bytes:
        key = url.split(f"{self.bucket}.s3.{settings.aws_region}.amazonaws.com/")[-1]
        response = self.s3.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()
```

**Step 4: Run test to verify it passes**

```bash
cd backend && python -m pytest tests/test_storage.py -v
# Expected: PASS
```

**Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add S3 storage service for file uploads"
```

---

## Task 5: Book CRUD Endpoints

**Files:**
- Create: `backend/app/schemas/book.py`
- Create: `backend/app/routers/books.py`
- Test: `backend/tests/test_books.py`

**Step 1: Write the failing test**

```python
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app


async def get_auth_token(client: AsyncClient) -> str:
    await client.post("/auth/signup", json={
        "email": "bookuser@example.com",
        "name": "Book User",
        "password": "securepass123",
    })
    resp = await client.post("/auth/login", json={
        "email": "bookuser@example.com",
        "password": "securepass123",
    })
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_create_book():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        token = await get_auth_token(client)
        resp = await client.post(
            "/books/",
            json={"kid_name": "Luna", "kid_age": 5, "moral": "kindness"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 201
    data = resp.json()
    assert data["kid_name"] == "Luna"
    assert data["status"] == "pending"


@pytest.mark.asyncio
async def test_list_books():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        token = await get_auth_token(client)
        await client.post(
            "/books/",
            json={"kid_name": "Max", "kid_age": 7, "moral": "courage"},
            headers={"Authorization": f"Bearer {token}"},
        )
        resp = await client.get("/books/", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_get_book():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        token = await get_auth_token(client)
        create_resp = await client.post(
            "/books/",
            json={"kid_name": "Zoe", "kid_age": 4, "moral": "empathy"},
            headers={"Authorization": f"Bearer {token}"},
        )
        book_id = create_resp.json()["id"]
        resp = await client.get(f"/books/{book_id}", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["kid_name"] == "Zoe"
```

**Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/test_books.py -v
# Expected: FAIL
```

**Step 3: Create schemas/book.py**

```python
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
```

**Step 4: Create routers/books.py**

```python
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.book import Book
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.book import BookCreate, BookResponse, BookListResponse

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
```

**Step 5: Run tests**

```bash
cd backend && python -m pytest tests/test_books.py -v
# Expected: PASS
```

**Step 6: Commit**

```bash
git add backend/
git commit -m "feat: add book CRUD endpoints with auth"
```

---

## Task 6: LangGraph Pipeline — State + Story Writer Node

**Files:**
- Create: `backend/app/pipeline/state.py`
- Create: `backend/app/pipeline/nodes/story_writer.py`
- Test: `backend/tests/test_pipeline_nodes.py`

**Step 1: Write the failing test**

```python
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.pipeline.state import BookPipelineState
from app.pipeline.nodes.story_writer import story_writer_node


@pytest.mark.asyncio
async def test_story_writer_generates_pages():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='''[
        {"page_number": 1, "text": "Once upon a time, Luna found a lost puppy."},
        {"page_number": 2, "text": "Luna decided to help the puppy find its home."}
    ]''')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    state: BookPipelineState = {
        "kid_name": "Luna",
        "kid_age": 5,
        "moral": "kindness",
        "photo_url": "https://example.com/photo.jpg",
        "story_pages": [],
        "image_prompts": [],
        "image_urls": [],
        "revision_count": 0,
        "retry_counts": {},
        "current_step": "story_writer",
        "error": None,
    }

    with patch("app.pipeline.nodes.story_writer.get_anthropic_client", return_value=mock_client):
        result = await story_writer_node(state)

    assert len(result["story_pages"]) == 2
    assert result["story_pages"][0]["page_number"] == 1
    assert "Luna" in result["story_pages"][0]["text"]
```

**Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/test_pipeline_nodes.py::test_story_writer_generates_pages -v
# Expected: FAIL
```

**Step 3: Create pipeline state**

```python
from typing import TypedDict


class StoryPage(TypedDict):
    page_number: int
    text: str


class BookPipelineState(TypedDict):
    kid_name: str
    kid_age: int
    moral: str
    photo_url: str
    story_pages: list[StoryPage]
    image_prompts: list[str]
    image_urls: list[str]
    revision_count: int
    retry_counts: dict[int, int]  # page_number -> retry count
    current_step: str
    error: str | None
```

**Step 4: Create story_writer node**

```python
import json

import anthropic

from app.config import settings
from app.pipeline.state import BookPipelineState


def get_anthropic_client() -> anthropic.AsyncAnthropic:
    return anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)


async def story_writer_node(state: BookPipelineState) -> dict:
    client = get_anthropic_client()

    prompt = f"""Write a children's story for a {state['kid_age']}-year-old child named {state['kid_name']}.

The story must teach the moral of {state['moral']}.

The story should be 15-20 pages long. Each page should have 2-3 sentences appropriate for the child's age.

{state['kid_name']} is the main character of the story.

Return ONLY a JSON array of objects with "page_number" and "text" keys. No other text.

Example format:
[
  {{"page_number": 1, "text": "Once upon a time..."}},
  {{"page_number": 2, "text": "The next day..."}}
]"""

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = response.content[0].text
    pages = json.loads(raw_text)

    return {
        "story_pages": pages,
        "current_step": "story_editor",
    }
```

**Step 5: Run test**

```bash
cd backend && python -m pytest tests/test_pipeline_nodes.py::test_story_writer_generates_pages -v
# Expected: PASS
```

**Step 6: Commit**

```bash
git add backend/
git commit -m "feat: add LangGraph pipeline state and story writer node"
```

---

## Task 7: Story Editor Node

**Files:**
- Create: `backend/app/pipeline/nodes/story_editor.py`
- Test: `backend/tests/test_pipeline_nodes.py` (append)

**Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_story_editor_approves_good_story():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"approved": true, "feedback": "Great story!", "revised_pages": []}')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    state: BookPipelineState = {
        "kid_name": "Luna",
        "kid_age": 5,
        "moral": "kindness",
        "photo_url": "https://example.com/photo.jpg",
        "story_pages": [
            {"page_number": 1, "text": "Once upon a time, Luna found a lost puppy."},
            {"page_number": 2, "text": "Luna decided to help the puppy find its home."},
        ],
        "image_prompts": [],
        "image_urls": [],
        "revision_count": 0,
        "retry_counts": {},
        "current_step": "story_editor",
        "error": None,
    }

    with patch("app.pipeline.nodes.story_editor.get_anthropic_client", return_value=mock_client):
        result = await story_editor_node(state)

    assert result["current_step"] == "art_director"
```

**Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/test_pipeline_nodes.py::test_story_editor_approves_good_story -v
# Expected: FAIL
```

**Step 3: Create story_editor node**

```python
import json

from app.pipeline.nodes.story_writer import get_anthropic_client
from app.pipeline.state import BookPipelineState


async def story_editor_node(state: BookPipelineState) -> dict:
    client = get_anthropic_client()

    story_text = "\n".join(
        f"Page {p['page_number']}: {p['text']}" for p in state["story_pages"]
    )

    prompt = f"""You are a children's book editor. Review this story for a {state['kid_age']}-year-old named {state['kid_name']}.

Moral the story should teach: {state['moral']}

Story:
{story_text}

Evaluate for:
1. Age-appropriateness of language
2. Whether the moral of {state['moral']} is clearly woven into the story
3. Story coherence and engagement
4. Appropriate length (15-20 pages, 2-3 sentences each)

Return ONLY a JSON object:
- "approved": true/false
- "feedback": string explaining issues (if not approved)
- "revised_pages": [] if approved, or the full revised page list if changes needed

Format: {{"approved": true/false, "feedback": "...", "revised_pages": []}}"""

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    result = json.loads(response.content[0].text)

    if result["approved"] or state["revision_count"] >= 2:
        return {
            "story_pages": result["revised_pages"] if result["revised_pages"] else state["story_pages"],
            "current_step": "art_director",
        }
    else:
        return {
            "story_pages": result["revised_pages"] if result["revised_pages"] else state["story_pages"],
            "revision_count": state["revision_count"] + 1,
            "current_step": "story_writer",
        }
```

**Step 4: Run test**

```bash
cd backend && python -m pytest tests/test_pipeline_nodes.py::test_story_editor_approves_good_story -v
# Expected: PASS
```

**Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add story editor node with revision loop"
```

---

## Task 8: Art Director Node

**Files:**
- Create: `backend/app/pipeline/nodes/art_director.py`
- Test: `backend/tests/test_pipeline_nodes.py` (append)

**Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_art_director_generates_prompts():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='["A 5-year-old girl with brown hair finding a puppy in a park, photorealistic", "The girl walking with the puppy along a path, photorealistic"]')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    state: BookPipelineState = {
        "kid_name": "Luna",
        "kid_age": 5,
        "moral": "kindness",
        "photo_url": "https://example.com/photo.jpg",
        "story_pages": [
            {"page_number": 1, "text": "Once upon a time, Luna found a lost puppy."},
            {"page_number": 2, "text": "Luna decided to help the puppy find its home."},
        ],
        "image_prompts": [],
        "image_urls": [],
        "revision_count": 0,
        "retry_counts": {},
        "current_step": "art_director",
        "error": None,
    }

    with patch("app.pipeline.nodes.art_director.get_anthropic_client", return_value=mock_client):
        result = await art_director_node(state)

    assert len(result["image_prompts"]) == 2
    assert result["current_step"] == "image_generator"
```

**Step 2: Create art_director node**

```python
import json

from app.pipeline.nodes.story_writer import get_anthropic_client
from app.pipeline.state import BookPipelineState


async def art_director_node(state: BookPipelineState) -> dict:
    client = get_anthropic_client()

    story_text = "\n".join(
        f"Page {p['page_number']}: {p['text']}" for p in state["story_pages"]
    )

    prompt = f"""You are an art director for a children's picture book. Create one image generation prompt per page.

The main character is a {state['kid_age']}-year-old child named {state['kid_name']}.

Story:
{story_text}

For each page, create a detailed prompt for a photorealistic image generator. Include:
- Scene description matching the page text
- Character description (the child as the main character)
- Setting, lighting, mood
- Art style: photorealistic children's book illustration
- Ensure visual consistency across all prompts

Return ONLY a JSON array of strings, one prompt per page. The array length must match the number of pages.

Example: ["prompt for page 1", "prompt for page 2"]"""

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    prompts = json.loads(response.content[0].text)

    return {
        "image_prompts": prompts,
        "current_step": "image_generator",
    }
```

**Step 3: Run test**

```bash
cd backend && python -m pytest tests/test_pipeline_nodes.py::test_art_director_generates_prompts -v
# Expected: PASS
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: add art director node for image prompt generation"
```

---

## Task 9: Image Generator Node (OpenAI gpt-image-1)

**Files:**
- Create: `backend/app/pipeline/nodes/image_generator.py`
- Test: `backend/tests/test_pipeline_nodes.py` (append)

**Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_image_generator_creates_images():
    mock_openai = AsyncMock()
    mock_image_response = MagicMock()
    mock_image_response.data = [MagicMock(b64_json="ZmFrZWltYWdl")]  # base64 of "fakeimage"
    mock_openai.images.generate = AsyncMock(return_value=mock_image_response)

    mock_storage = AsyncMock()
    mock_storage.upload_file = AsyncMock(return_value="https://s3.example.com/images/1.png")

    state: BookPipelineState = {
        "kid_name": "Luna",
        "kid_age": 5,
        "moral": "kindness",
        "photo_url": "https://example.com/photo.jpg",
        "story_pages": [
            {"page_number": 1, "text": "Luna found a puppy."},
        ],
        "image_prompts": ["A girl finding a puppy in a park"],
        "image_urls": [],
        "revision_count": 0,
        "retry_counts": {},
        "current_step": "image_generator",
        "error": None,
    }

    with patch("app.pipeline.nodes.image_generator.get_openai_client", return_value=mock_openai), \
         patch("app.pipeline.nodes.image_generator.get_storage_service", return_value=mock_storage):
        result = await image_generator_node(state)

    assert len(result["image_urls"]) == 1
    assert result["current_step"] == "art_critic"
```

**Step 2: Create image_generator node**

```python
import base64

from openai import AsyncOpenAI

from app.config import settings
from app.pipeline.state import BookPipelineState
from app.services.storage import StorageService


def get_openai_client() -> AsyncOpenAI:
    return AsyncOpenAI(api_key=settings.openai_api_key)


def get_storage_service() -> StorageService:
    return StorageService()


async def image_generator_node(state: BookPipelineState) -> dict:
    client = get_openai_client()
    storage = get_storage_service()

    image_urls = []
    for i, prompt in enumerate(state["image_prompts"]):
        page_num = i + 1

        # Skip pages that already have images (for retry scenarios)
        if i < len(state["image_urls"]) and state["image_urls"][i]:
            image_urls.append(state["image_urls"][i])
            continue

        full_prompt = (
            f"{prompt}\n\n"
            f"The main character is a {state['kid_age']}-year-old child named {state['kid_name']}. "
            f"Style: photorealistic children's book illustration, warm lighting, vibrant colors."
        )

        response = await client.images.generate(
            model="gpt-image-1",
            prompt=full_prompt,
            n=1,
            size="1024x1024",
            response_format="b64_json",
        )

        image_bytes = base64.b64decode(response.data[0].b64_json)
        url = await storage.upload_file(
            file_content=image_bytes,
            filename=f"page_{page_num}.png",
            content_type="image/png",
            folder=f"books/images",
        )
        image_urls.append(url)

    return {
        "image_urls": image_urls,
        "current_step": "art_critic",
    }
```

**Step 3: Run test**

```bash
cd backend && python -m pytest tests/test_pipeline_nodes.py::test_image_generator_creates_images -v
# Expected: PASS
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: add image generator node using OpenAI gpt-image-1"
```

---

## Task 10: Art Critic Node

**Files:**
- Create: `backend/app/pipeline/nodes/art_critic.py`
- Test: `backend/tests/test_pipeline_nodes.py` (append)

**Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_art_critic_approves_good_images():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"approved": true, "rejected_pages": []}')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    state: BookPipelineState = {
        "kid_name": "Luna",
        "kid_age": 5,
        "moral": "kindness",
        "photo_url": "https://example.com/photo.jpg",
        "story_pages": [{"page_number": 1, "text": "Luna found a puppy."}],
        "image_prompts": ["A girl finding a puppy"],
        "image_urls": ["https://s3.example.com/images/1.png"],
        "revision_count": 0,
        "retry_counts": {},
        "current_step": "art_critic",
        "error": None,
    }

    with patch("app.pipeline.nodes.art_critic.get_anthropic_client", return_value=mock_client):
        result = await art_critic_node(state)

    assert result["current_step"] == "pdf_composer"
```

**Step 2: Create art_critic node**

```python
import json

from app.pipeline.nodes.story_writer import get_anthropic_client
from app.pipeline.state import BookPipelineState

MAX_RETRIES_PER_PAGE = 3


async def art_critic_node(state: BookPipelineState) -> dict:
    client = get_anthropic_client()

    evaluations = []
    for i, (prompt, url) in enumerate(zip(state["image_prompts"], state["image_urls"])):
        page_num = i + 1
        story_text = state["story_pages"][i]["text"]

        response = await client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": f"""Evaluate this children's book illustration.

Page text: "{story_text}"
Image prompt used: "{prompt}"

Check:
1. Does the image match the story text?
2. Is it appropriate for a children's book?
3. Is the quality acceptable?

Return JSON: {{"page_number": {page_num}, "approved": true/false, "reason": "..."}}"""},
                    {"type": "image", "source": {"type": "url", "url": url}},
                ],
            }],
        )

        evaluations.append(json.loads(response.content[0].text))

    rejected_pages = [e["page_number"] for e in evaluations if not e["approved"]]
    retry_counts = dict(state["retry_counts"])

    # Check if any rejected pages have exceeded max retries
    pages_over_limit = []
    for page_num in rejected_pages:
        retry_counts[page_num] = retry_counts.get(page_num, 0) + 1
        if retry_counts[page_num] >= MAX_RETRIES_PER_PAGE:
            pages_over_limit.append(page_num)

    # Remove pages over limit from rejected (accept them as-is)
    rejected_pages = [p for p in rejected_pages if p not in pages_over_limit]

    if rejected_pages:
        # Clear URLs for rejected pages so image_generator regenerates them
        image_urls = list(state["image_urls"])
        for page_num in rejected_pages:
            image_urls[page_num - 1] = ""
        return {
            "image_urls": image_urls,
            "retry_counts": retry_counts,
            "current_step": "image_generator",
        }

    return {
        "retry_counts": retry_counts,
        "current_step": "pdf_composer",
    }
```

**Step 3: Run test**

```bash
cd backend && python -m pytest tests/test_pipeline_nodes.py::test_art_critic_approves_good_images -v
# Expected: PASS
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: add art critic node with retry logic"
```

---

## Task 11: PDF Composer Node

**Files:**
- Create: `backend/app/pipeline/nodes/pdf_composer.py`
- Test: `backend/tests/test_pipeline_nodes.py` (append)

**Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_pdf_composer_creates_pdf():
    mock_storage = AsyncMock()
    mock_storage.upload_file = AsyncMock(return_value="https://s3.example.com/books/book.pdf")
    mock_storage.download_file = AsyncMock(return_value=b"fake image bytes")

    state: BookPipelineState = {
        "kid_name": "Luna",
        "kid_age": 5,
        "moral": "kindness",
        "photo_url": "https://example.com/photo.jpg",
        "story_pages": [
            {"page_number": 1, "text": "Luna found a puppy."},
            {"page_number": 2, "text": "Luna helped the puppy."},
        ],
        "image_prompts": ["prompt1", "prompt2"],
        "image_urls": [
            "https://s3.example.com/images/1.png",
            "https://s3.example.com/images/2.png",
        ],
        "revision_count": 0,
        "retry_counts": {},
        "current_step": "pdf_composer",
        "error": None,
    }

    with patch("app.pipeline.nodes.pdf_composer.get_storage_service", return_value=mock_storage), \
         patch("app.pipeline.nodes.pdf_composer.generate_pdf_bytes", return_value=b"%PDF-fake"):
        result = await pdf_composer_node(state)

    assert result["pdf_url"].endswith(".pdf")
    assert result["current_step"] == "done"
```

**Step 2: Create pdf_composer node**

```python
import base64

from app.pipeline.nodes.image_generator import get_storage_service
from app.pipeline.state import BookPipelineState


def generate_pdf_bytes(kid_name: str, moral: str, pages: list[dict], image_data: list[bytes]) -> bytes:
    """Generate a PDF from story pages and images using WeasyPrint."""
    from weasyprint import HTML

    html_parts = [f"""
    <html><head><style>
        @page {{ size: A4; margin: 0; }}
        body {{ font-family: 'Georgia', serif; margin: 0; padding: 0; }}
        .cover {{ display: flex; flex-direction: column; align-items: center;
                  justify-content: center; height: 100vh; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                  color: white; text-align: center; }}
        .cover h1 {{ font-size: 48px; margin-bottom: 10px; }}
        .cover h2 {{ font-size: 24px; font-weight: normal; opacity: 0.9; }}
        .page {{ page-break-before: always; display: flex; flex-direction: column;
                 align-items: center; padding: 40px; height: calc(100vh - 80px); }}
        .page img {{ max-width: 100%; max-height: 60vh; border-radius: 12px;
                     box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
        .page p {{ font-size: 22px; line-height: 1.6; text-align: center;
                   margin-top: 30px; max-width: 600px; }}
    </style></head><body>
    <div class="cover">
        <h1>{kid_name}'s Adventure</h1>
        <h2>A story about {moral}</h2>
    </div>
    """]

    for i, page in enumerate(pages):
        img_b64 = base64.b64encode(image_data[i]).decode() if i < len(image_data) else ""
        html_parts.append(f"""
        <div class="page">
            <img src="data:image/png;base64,{img_b64}" alt="Page {page['page_number']}" />
            <p>{page['text']}</p>
        </div>
        """)

    html_parts.append("</body></html>")
    html_string = "".join(html_parts)

    return HTML(string=html_string).write_pdf()


async def pdf_composer_node(state: BookPipelineState) -> dict:
    storage = get_storage_service()

    # Download all images
    image_data = []
    for url in state["image_urls"]:
        data = await storage.download_file(url)
        image_data.append(data)

    # Generate PDF
    pdf_bytes = generate_pdf_bytes(
        kid_name=state["kid_name"],
        moral=state["moral"],
        pages=state["story_pages"],
        image_data=image_data,
    )

    # Upload PDF
    pdf_url = await storage.upload_file(
        file_content=pdf_bytes,
        filename="book.pdf",
        content_type="application/pdf",
        folder="books/pdfs",
    )

    return {
        "pdf_url": pdf_url,
        "current_step": "done",
    }
```

**Step 3: Run test**

```bash
cd backend && python -m pytest tests/test_pipeline_nodes.py::test_pdf_composer_creates_pdf -v
# Expected: PASS
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: add PDF composer node with WeasyPrint"
```

---

## Task 12: Assemble LangGraph Pipeline

**Files:**
- Create: `backend/app/pipeline/graph.py`
- Test: `backend/tests/test_pipeline_graph.py`

**Step 1: Write the failing test**

```python
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.pipeline.graph import build_book_pipeline
from app.pipeline.state import BookPipelineState


@pytest.mark.asyncio
async def test_pipeline_graph_compiles():
    graph = build_book_pipeline()
    assert graph is not None


@pytest.mark.asyncio
async def test_pipeline_graph_has_correct_nodes():
    graph = build_book_pipeline()
    node_names = set(graph.nodes.keys())
    expected = {"story_writer", "story_editor", "art_director", "image_generator", "art_critic", "pdf_composer"}
    # LangGraph adds __start__ and __end__ nodes
    assert expected.issubset(node_names)
```

**Step 2: Create graph.py**

```python
from typing import Literal

from langgraph.graph import StateGraph, START, END

from app.pipeline.state import BookPipelineState
from app.pipeline.nodes.story_writer import story_writer_node
from app.pipeline.nodes.story_editor import story_editor_node
from app.pipeline.nodes.art_director import art_director_node
from app.pipeline.nodes.image_generator import image_generator_node
from app.pipeline.nodes.art_critic import art_critic_node
from app.pipeline.nodes.pdf_composer import pdf_composer_node


def route_after_editor(state: BookPipelineState) -> Literal["story_writer", "art_director"]:
    if state["current_step"] == "story_writer":
        return "story_writer"
    return "art_director"


def route_after_critic(state: BookPipelineState) -> Literal["image_generator", "pdf_composer"]:
    if state["current_step"] == "image_generator":
        return "image_generator"
    return "pdf_composer"


def build_book_pipeline():
    builder = StateGraph(BookPipelineState)

    builder.add_node("story_writer", story_writer_node)
    builder.add_node("story_editor", story_editor_node)
    builder.add_node("art_director", art_director_node)
    builder.add_node("image_generator", image_generator_node)
    builder.add_node("art_critic", art_critic_node)
    builder.add_node("pdf_composer", pdf_composer_node)

    builder.add_edge(START, "story_writer")
    builder.add_edge("story_writer", "story_editor")
    builder.add_conditional_edges("story_editor", route_after_editor)
    builder.add_edge("art_director", "image_generator")
    builder.add_edge("image_generator", "art_critic")
    builder.add_conditional_edges("art_critic", route_after_critic)
    builder.add_edge("pdf_composer", END)

    return builder.compile()
```

**Step 3: Run test**

```bash
cd backend && python -m pytest tests/test_pipeline_graph.py -v
# Expected: PASS
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: assemble LangGraph pipeline with conditional routing"
```

---

## Task 13: Celery Task + Book Generation Endpoint

**Files:**
- Create: `backend/app/tasks/generate_book.py`
- Modify: `backend/app/routers/books.py` — add `/books/{id}/generate` endpoint
- Modify: `backend/app/main.py` — add Celery app

**Step 1: Create Celery app**

Create `backend/app/celery_app.py`:

```python
from celery import Celery

from app.config import settings

celery_app = Celery(
    "meandminebooks",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)
```

**Step 2: Create the generate_book task**

```python
import asyncio

from app.celery_app import celery_app
from app.pipeline.graph import build_book_pipeline
from app.pipeline.state import BookPipelineState
from app.database import SessionLocal
from app.models.book import Book, BookPage, BookStatus
from sqlalchemy import select


@celery_app.task(bind=True, max_retries=1)
def generate_book_task(self, book_id: str, photo_url: str):
    """Run the full book generation pipeline as a Celery task."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(_run_pipeline(book_id, photo_url))
    except Exception as exc:
        loop.run_until_complete(_mark_failed(book_id, str(exc)))
        raise
    finally:
        loop.close()


async def _run_pipeline(book_id: str, photo_url: str):
    # Get book info from DB
    async with SessionLocal() as db:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one()
        book.status = BookStatus.GENERATING
        await db.commit()

    # Build and run pipeline
    pipeline = build_book_pipeline()
    initial_state: BookPipelineState = {
        "kid_name": book.kid_name,
        "kid_age": book.kid_age,
        "moral": book.moral.value,
        "photo_url": photo_url,
        "story_pages": [],
        "image_prompts": [],
        "image_urls": [],
        "revision_count": 0,
        "retry_counts": {},
        "current_step": "story_writer",
        "error": None,
    }

    final_state = await pipeline.ainvoke(initial_state)

    # Save results to DB
    async with SessionLocal() as db:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one()
        book.status = BookStatus.COMPLETED
        book.pdf_url = final_state.get("pdf_url")

        for page_data in final_state["story_pages"]:
            idx = page_data["page_number"] - 1
            page = BookPage(
                book_id=book.id,
                page_number=page_data["page_number"],
                story_text=page_data["text"],
                image_prompt=final_state["image_prompts"][idx] if idx < len(final_state["image_prompts"]) else None,
                image_url=final_state["image_urls"][idx] if idx < len(final_state["image_urls"]) else None,
            )
            db.add(page)

        await db.commit()


async def _mark_failed(book_id: str, error: str):
    async with SessionLocal() as db:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one()
        book.status = BookStatus.FAILED
        await db.commit()
```

**Step 3: Add generate endpoint to books router**

Append to `backend/app/routers/books.py`:

```python
from app.tasks.generate_book import generate_book_task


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

    # Get the first photo URL
    from app.models.kid_photo import KidPhoto
    photo_result = await db.execute(
        select(KidPhoto).where(KidPhoto.book_id == book_id).limit(1)
    )
    photo = photo_result.scalar_one_or_none()
    if not photo:
        raise HTTPException(status_code=400, detail="Please upload a photo first")

    generate_book_task.delay(str(book_id), photo.storage_url)
    return {"message": "Book generation started", "book_id": str(book_id)}
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: add Celery task for book generation pipeline"
```

---

## Task 14: Photo Upload Endpoint

**Files:**
- Modify: `backend/app/routers/books.py` — add photo upload
- Test: `backend/tests/test_books.py` (append)

**Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_upload_photo():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        token = await get_auth_token(client)
        create_resp = await client.post(
            "/books/",
            json={"kid_name": "Photo Kid", "kid_age": 6, "moral": "honesty"},
            headers={"Authorization": f"Bearer {token}"},
        )
        book_id = create_resp.json()["id"]

        # Upload a fake photo
        resp = await client.post(
            f"/books/{book_id}/photos",
            files={"file": ("kid.jpg", b"fake-image-bytes", "image/jpeg")},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 201
    assert "storage_url" in resp.json()
```

**Step 2: Add photo upload endpoint**

Append to `backend/app/routers/books.py`:

```python
from fastapi import UploadFile, File
from app.models.kid_photo import KidPhoto
from app.services.storage import StorageService


@router.post("/{book_id}/photos", status_code=status.HTTP_201_CREATED)
async def upload_photo(
    book_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Verify book belongs to user
    result = await db.execute(
        select(Book).where(Book.id == book_id, Book.user_id == current_user.id)
    )
    book = result.scalar_one_or_none()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # Validate file type
    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="File must be JPEG, PNG, or WebP")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:  # 10MB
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
```

**Step 3: Mock S3 in test conftest and run tests**

Update test to mock storage:

```bash
cd backend && python -m pytest tests/test_books.py::test_upload_photo -v
# Expected: PASS (with storage mocked)
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: add photo upload endpoint with S3 storage"
```

---

## Task 15: Frontend Scaffolding

**Files:**
- Create: `frontend/` — full Next.js project

**Step 1: Create Next.js project**

```bash
cd /Users/sachitdabas/mamb
npx create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir --import-alias "@/*" --use-npm
```

**Step 2: Install dependencies**

```bash
cd frontend
npm install next-auth @auth/core
npm install axios
npx shadcn@latest init -d
npx shadcn@latest add button card input label select textarea toast progress
```

**Step 3: Create .env.local.example**

```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXTAUTH_SECRET=change-me-in-production
NEXTAUTH_URL=http://localhost:3000
```

**Step 4: Create API client**

Create `frontend/src/lib/api.ts`:

```typescript
import axios from "axios";

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL,
});

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export default api;
```

**Step 5: Create types**

Create `frontend/src/types/index.ts`:

```typescript
export type Moral =
  | "kindness"
  | "honesty"
  | "courage"
  | "sharing"
  | "empathy"
  | "patience"
  | "gratitude"
  | "respect";

export type BookStatus = "pending" | "generating" | "completed" | "failed";

export interface Book {
  id: string;
  kid_name: string;
  kid_age: number;
  moral: Moral;
  status: BookStatus;
  pdf_url: string | null;
  created_at: string;
  pages: BookPage[];
}

export interface BookPage {
  id: string;
  page_number: number;
  story_text: string;
  image_prompt: string | null;
  image_url: string | null;
}

export interface User {
  id: string;
  email: string;
  name: string;
}
```

**Step 6: Verify it runs**

```bash
cd frontend && npm run dev
# Verify: http://localhost:3000 loads
```

**Step 7: Commit**

```bash
git add frontend/
git commit -m "feat: scaffold Next.js frontend with shadcn/ui and API client"
```

---

## Task 16: Frontend Auth Pages (Login + Signup)

**Files:**
- Create: `frontend/src/app/login/page.tsx`
- Create: `frontend/src/app/signup/page.tsx`
- Create: `frontend/src/components/navbar.tsx`
- Modify: `frontend/src/app/layout.tsx`

**Step 1: Create signup page**

```tsx
// frontend/src/app/signup/page.tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import api from "@/lib/api";

export default function SignupPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setLoading(true);
    setError("");
    const formData = new FormData(e.currentTarget);

    try {
      await api.post("/auth/signup", {
        email: formData.get("email"),
        name: formData.get("name"),
        password: formData.get("password"),
      });
      router.push("/login");
    } catch {
      setError("Signup failed. Email may already be registered.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Create your account</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label htmlFor="name">Name</Label>
              <Input id="name" name="name" required />
            </div>
            <div>
              <Label htmlFor="email">Email</Label>
              <Input id="email" name="email" type="email" required />
            </div>
            <div>
              <Label htmlFor="password">Password</Label>
              <Input id="password" name="password" type="password" required minLength={8} />
            </div>
            {error && <p className="text-sm text-red-500">{error}</p>}
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? "Creating account..." : "Sign up"}
            </Button>
            <p className="text-center text-sm text-muted-foreground">
              Already have an account? <Link href="/login" className="underline">Log in</Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
```

**Step 2: Create login page**

```tsx
// frontend/src/app/login/page.tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import api from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setLoading(true);
    setError("");
    const formData = new FormData(e.currentTarget);

    try {
      const resp = await api.post("/auth/login", {
        email: formData.get("email"),
        password: formData.get("password"),
      });
      localStorage.setItem("token", resp.data.access_token);
      router.push("/create");
    } catch {
      setError("Invalid email or password.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Welcome back</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label htmlFor="email">Email</Label>
              <Input id="email" name="email" type="email" required />
            </div>
            <div>
              <Label htmlFor="password">Password</Label>
              <Input id="password" name="password" type="password" required />
            </div>
            {error && <p className="text-sm text-red-500">{error}</p>}
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? "Logging in..." : "Log in"}
            </Button>
            <p className="text-center text-sm text-muted-foreground">
              Don't have an account? <Link href="/signup" className="underline">Sign up</Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
```

**Step 3: Create navbar**

```tsx
// frontend/src/components/navbar.tsx
"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";

export function Navbar() {
  const router = useRouter();
  const isLoggedIn = typeof window !== "undefined" && !!localStorage.getItem("token");

  function handleLogout() {
    localStorage.removeItem("token");
    router.push("/login");
  }

  return (
    <nav className="border-b">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
        <Link href="/" className="text-xl font-bold">
          meandminebooks
        </Link>
        <div className="flex items-center gap-4">
          {isLoggedIn ? (
            <>
              <Link href="/create">
                <Button variant="ghost">Create Book</Button>
              </Link>
              <Link href="/books">
                <Button variant="ghost">My Books</Button>
              </Link>
              <Button variant="outline" onClick={handleLogout}>
                Log out
              </Button>
            </>
          ) : (
            <>
              <Link href="/login">
                <Button variant="ghost">Log in</Button>
              </Link>
              <Link href="/signup">
                <Button>Sign up</Button>
              </Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}
```

**Step 4: Update layout.tsx to include navbar**

```tsx
// frontend/src/app/layout.tsx
import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Navbar } from "@/components/navbar";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "meandminebooks",
  description: "Personalized AI-generated children's books",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <Navbar />
        <main>{children}</main>
      </body>
    </html>
  );
}
```

**Step 5: Commit**

```bash
git add frontend/
git commit -m "feat: add auth pages (login, signup) and navbar"
```

---

## Task 17: Create Book Page (Photo Upload + Moral Selection)

**Files:**
- Create: `frontend/src/app/create/page.tsx`
- Create: `frontend/src/components/photo-upload.tsx`
- Create: `frontend/src/components/moral-picker.tsx`

**Step 1: Create moral picker component**

```tsx
// frontend/src/components/moral-picker.tsx
"use client";

import { Moral } from "@/types";

const MORALS: { value: Moral; label: string; emoji: string }[] = [
  { value: "kindness", label: "Kindness", emoji: "\u2764\uFE0F" },
  { value: "honesty", label: "Honesty", emoji: "\u2B50" },
  { value: "courage", label: "Courage", emoji: "\uD83E\uDD81" },
  { value: "sharing", label: "Sharing", emoji: "\uD83E\uDD1D" },
  { value: "empathy", label: "Empathy", emoji: "\uD83E\uDD17" },
  { value: "patience", label: "Patience", emoji: "\uD83C\uDF3F" },
  { value: "gratitude", label: "Gratitude", emoji: "\uD83D\uDE4F" },
  { value: "respect", label: "Respect", emoji: "\uD83C\uDF1F" },
];

interface MoralPickerProps {
  value: Moral | null;
  onChange: (moral: Moral) => void;
}

export function MoralPicker({ value, onChange }: MoralPickerProps) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {MORALS.map((moral) => (
        <button
          key={moral.value}
          type="button"
          onClick={() => onChange(moral.value)}
          className={`rounded-lg border-2 p-4 text-center transition-all hover:border-primary ${
            value === moral.value
              ? "border-primary bg-primary/10"
              : "border-muted"
          }`}
        >
          <div className="text-2xl">{moral.emoji}</div>
          <div className="mt-1 text-sm font-medium">{moral.label}</div>
        </button>
      ))}
    </div>
  );
}
```

**Step 2: Create photo upload component**

```tsx
// frontend/src/components/photo-upload.tsx
"use client";

import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";

interface PhotoUploadProps {
  onFileSelect: (file: File) => void;
  preview: string | null;
}

export function PhotoUpload({ onFileSelect, preview }: PhotoUploadProps) {
  const [dragActive, setDragActive] = useState(false);

  const handleFile = useCallback(
    (file: File) => {
      const allowed = ["image/jpeg", "image/png", "image/webp"];
      if (!allowed.includes(file.type)) {
        alert("Please upload a JPEG, PNG, or WebP image.");
        return;
      }
      if (file.size > 10 * 1024 * 1024) {
        alert("File must be under 10MB.");
        return;
      }
      onFileSelect(file);
    },
    [onFileSelect]
  );

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
      onDragLeave={() => setDragActive(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragActive(false);
        if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
      }}
      className={`flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 transition-colors ${
        dragActive ? "border-primary bg-primary/5" : "border-muted"
      }`}
    >
      {preview ? (
        <img src={preview} alt="Preview" className="mb-4 h-48 w-48 rounded-lg object-cover" />
      ) : (
        <div className="mb-4 text-4xl text-muted-foreground">📷</div>
      )}
      <p className="mb-2 text-sm text-muted-foreground">
        Drag and drop a photo, or click to browse
      </p>
      <Button
        type="button"
        variant="outline"
        onClick={() => {
          const input = document.createElement("input");
          input.type = "file";
          input.accept = "image/jpeg,image/png,image/webp";
          input.onchange = (e) => {
            const file = (e.target as HTMLInputElement).files?.[0];
            if (file) handleFile(file);
          };
          input.click();
        }}
      >
        Choose Photo
      </Button>
    </div>
  );
}
```

**Step 3: Create the create book page**

```tsx
// frontend/src/app/create/page.tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PhotoUpload } from "@/components/photo-upload";
import { MoralPicker } from "@/components/moral-picker";
import api from "@/lib/api";
import { Moral } from "@/types";

export default function CreateBookPage() {
  const router = useRouter();
  const [kidName, setKidName] = useState("");
  const [kidAge, setKidAge] = useState("");
  const [moral, setMoral] = useState<Moral | null>(null);
  const [photo, setPhoto] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handlePhotoSelect(file: File) {
    setPhoto(file);
    setPreview(URL.createObjectURL(file));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!photo || !moral) return;

    setLoading(true);
    setError("");

    try {
      // 1. Create book
      const bookResp = await api.post("/books/", {
        kid_name: kidName,
        kid_age: parseInt(kidAge),
        moral,
      });
      const bookId = bookResp.data.id;

      // 2. Upload photo
      const formData = new FormData();
      formData.append("file", photo);
      await api.post(`/books/${bookId}/photos`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      // 3. Start generation
      await api.post(`/books/${bookId}/generate`);

      // 4. Navigate to book page
      router.push(`/books/${bookId}`);
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-12">
      <Card>
        <CardHeader>
          <CardTitle className="text-2xl">Create a Book</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <Label>Upload a photo of your child</Label>
              <div className="mt-2">
                <PhotoUpload onFileSelect={handlePhotoSelect} preview={preview} />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="kidName">Child's Name</Label>
                <Input
                  id="kidName"
                  value={kidName}
                  onChange={(e) => setKidName(e.target.value)}
                  placeholder="Luna"
                  required
                />
              </div>
              <div>
                <Label htmlFor="kidAge">Age</Label>
                <Input
                  id="kidAge"
                  type="number"
                  min={1}
                  max={12}
                  value={kidAge}
                  onChange={(e) => setKidAge(e.target.value)}
                  placeholder="5"
                  required
                />
              </div>
            </div>

            <div>
              <Label>What moral should this story teach?</Label>
              <div className="mt-2">
                <MoralPicker value={moral} onChange={setMoral} />
              </div>
            </div>

            {error && <p className="text-sm text-red-500">{error}</p>}

            <Button
              type="submit"
              className="w-full"
              disabled={loading || !photo || !moral || !kidName || !kidAge}
            >
              {loading ? "Creating your book..." : "Create My Book ✨"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
```

**Step 4: Commit**

```bash
git add frontend/
git commit -m "feat: add create book page with photo upload and moral picker"
```

---

## Task 18: Book Viewer Page + Progress Tracking

**Files:**
- Create: `frontend/src/app/books/[id]/page.tsx`
- Create: `frontend/src/components/book-progress.tsx`
- Create: `frontend/src/components/book-viewer.tsx`
- Create: `frontend/src/app/books/page.tsx`

**Step 1: Add status polling endpoint to backend**

Append to `backend/app/routers/books.py`:

```python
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
```

**Step 2: Create progress component**

```tsx
// frontend/src/components/book-progress.tsx
"use client";

import { Progress } from "@/components/ui/progress";
import { BookStatus } from "@/types";

const STEPS = [
  { key: "pending", label: "Queued" },
  { key: "generating", label: "Creating your book..." },
  { key: "completed", label: "Done!" },
];

interface BookProgressProps {
  status: BookStatus;
}

export function BookProgress({ status }: BookProgressProps) {
  const stepIndex = STEPS.findIndex((s) => s.key === status);
  const progress = status === "completed" ? 100 : status === "generating" ? 50 : 10;

  return (
    <div className="space-y-4">
      <Progress value={progress} className="h-3" />
      <div className="flex justify-between text-sm text-muted-foreground">
        {STEPS.map((step, i) => (
          <span
            key={step.key}
            className={i <= stepIndex ? "font-medium text-primary" : ""}
          >
            {step.label}
          </span>
        ))}
      </div>
      {status === "generating" && (
        <p className="text-center text-sm text-muted-foreground">
          This takes about 10-20 minutes. We'll show the book when it's ready!
        </p>
      )}
    </div>
  );
}
```

**Step 3: Create book viewer component**

```tsx
// frontend/src/components/book-viewer.tsx
"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { BookPage } from "@/types";

interface BookViewerProps {
  pages: BookPage[];
  kidName: string;
  pdfUrl: string | null;
}

export function BookViewer({ pages, kidName, pdfUrl }: BookViewerProps) {
  const [currentPage, setCurrentPage] = useState(0);
  const page = pages[currentPage];

  return (
    <div className="space-y-6">
      <div className="overflow-hidden rounded-xl border bg-white shadow-lg">
        {page?.image_url && (
          <img
            src={page.image_url}
            alt={`Page ${page.page_number}`}
            className="h-96 w-full object-cover"
          />
        )}
        <div className="p-8">
          <p className="text-center text-xl leading-relaxed">{page?.story_text}</p>
        </div>
      </div>

      <div className="flex items-center justify-between">
        <Button
          variant="outline"
          onClick={() => setCurrentPage((p) => Math.max(0, p - 1))}
          disabled={currentPage === 0}
        >
          Previous
        </Button>
        <span className="text-sm text-muted-foreground">
          Page {currentPage + 1} of {pages.length}
        </span>
        <Button
          variant="outline"
          onClick={() => setCurrentPage((p) => Math.min(pages.length - 1, p + 1))}
          disabled={currentPage === pages.length - 1}
        >
          Next
        </Button>
      </div>

      {pdfUrl && (
        <div className="text-center">
          <a href={pdfUrl} target="_blank" rel="noopener noreferrer">
            <Button>Download PDF</Button>
          </a>
        </div>
      )}
    </div>
  );
}
```

**Step 4: Create book detail page**

```tsx
// frontend/src/app/books/[id]/page.tsx
"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { BookProgress } from "@/components/book-progress";
import { BookViewer } from "@/components/book-viewer";
import api from "@/lib/api";
import { Book } from "@/types";

export default function BookDetailPage() {
  const params = useParams();
  const bookId = params.id as string;
  const [book, setBook] = useState<Book | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchBook() {
      try {
        const resp = await api.get(`/books/${bookId}`);
        setBook(resp.data);
      } finally {
        setLoading(false);
      }
    }
    fetchBook();
  }, [bookId]);

  // Poll for status updates while generating
  useEffect(() => {
    if (!book || book.status === "completed" || book.status === "failed") return;

    const interval = setInterval(async () => {
      try {
        const resp = await api.get(`/books/${bookId}`);
        setBook(resp.data);
        if (resp.data.status === "completed" || resp.data.status === "failed") {
          clearInterval(interval);
        }
      } catch {
        // ignore polling errors
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [book?.status, bookId]);

  if (loading) return <div className="p-12 text-center">Loading...</div>;
  if (!book) return <div className="p-12 text-center">Book not found.</div>;

  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <Card>
        <CardHeader>
          <CardTitle>{book.kid_name}'s Book</CardTitle>
          <p className="text-sm text-muted-foreground">
            A story about {book.moral}
          </p>
        </CardHeader>
        <CardContent>
          {book.status === "completed" && book.pages.length > 0 ? (
            <BookViewer pages={book.pages} kidName={book.kid_name} pdfUrl={book.pdf_url} />
          ) : book.status === "failed" ? (
            <p className="text-center text-red-500">
              Something went wrong generating your book. Please try again.
            </p>
          ) : (
            <BookProgress status={book.status} />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
```

**Step 5: Create books list page**

```tsx
// frontend/src/app/books/page.tsx
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import api from "@/lib/api";
import { Book } from "@/types";

export default function BooksListPage() {
  const [books, setBooks] = useState<Book[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchBooks() {
      try {
        const resp = await api.get("/books/");
        setBooks(resp.data);
      } finally {
        setLoading(false);
      }
    }
    fetchBooks();
  }, []);

  if (loading) return <div className="p-12 text-center">Loading...</div>;

  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold">My Books</h1>
        <Link href="/create">
          <Button>Create New Book</Button>
        </Link>
      </div>

      {books.length === 0 ? (
        <p className="text-center text-muted-foreground">
          You haven't created any books yet.
        </p>
      ) : (
        <div className="space-y-4">
          {books.map((book) => (
            <Link key={book.id} href={`/books/${book.id}`}>
              <Card className="cursor-pointer transition-shadow hover:shadow-md">
                <CardContent className="flex items-center justify-between p-4">
                  <div>
                    <p className="font-medium">{book.kid_name}'s Book</p>
                    <p className="text-sm text-muted-foreground">
                      {book.moral} · {new Date(book.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-medium ${
                      book.status === "completed"
                        ? "bg-green-100 text-green-700"
                        : book.status === "generating"
                          ? "bg-yellow-100 text-yellow-700"
                          : book.status === "failed"
                            ? "bg-red-100 text-red-700"
                            : "bg-gray-100 text-gray-700"
                    }`}
                  >
                    {book.status}
                  </span>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
```

**Step 6: Commit**

```bash
git add frontend/ backend/
git commit -m "feat: add book viewer, progress tracking, and books list page"
```

---

## Task 19: Landing Page

**Files:**
- Modify: `frontend/src/app/page.tsx`

**Step 1: Create landing page**

```tsx
// frontend/src/app/page.tsx
import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function HomePage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-24 text-center">
      <h1 className="text-5xl font-bold tracking-tight">
        Turn your child into the
        <span className="text-primary"> hero of their own story</span>
      </h1>
      <p className="mx-auto mt-6 max-w-2xl text-xl text-muted-foreground">
        Upload a photo, pick a life lesson, and we'll create a beautiful
        personalized children's book starring your kid — powered by AI.
      </p>
      <div className="mt-10 flex items-center justify-center gap-4">
        <Link href="/create">
          <Button size="lg" className="text-lg px-8">
            Create a Book
          </Button>
        </Link>
        <Link href="/signup">
          <Button size="lg" variant="outline" className="text-lg px-8">
            Sign Up Free
          </Button>
        </Link>
      </div>
      <div className="mt-16 grid gap-8 sm:grid-cols-3">
        <div>
          <div className="text-3xl">📸</div>
          <h3 className="mt-2 font-semibold">Upload a Photo</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Just one photo of your child is all we need.
          </p>
        </div>
        <div>
          <div className="text-3xl">💡</div>
          <h3 className="mt-2 font-semibold">Pick a Moral</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Choose what life lesson the story should teach.
          </p>
        </div>
        <div>
          <div className="text-3xl">📖</div>
          <h3 className="mt-2 font-semibold">Get Your Book</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            AI creates a 15-20 page personalized storybook.
          </p>
        </div>
      </div>
    </div>
  );
}
```

**Step 2: Commit**

```bash
git add frontend/
git commit -m "feat: add landing page"
```

---

## Task 20: Docker Compose for Local Development

**Files:**
- Create: `docker-compose.yml`

**Step 1: Create docker-compose.yml**

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: mamb
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    env_file: ./backend/.env
    depends_on:
      - postgres
      - redis
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - ./backend:/app

  celery-worker:
    build: ./backend
    env_file: ./backend/.env
    depends_on:
      - postgres
      - redis
    command: celery -A app.celery_app worker --loglevel=info
    volumes:
      - ./backend:/app

volumes:
  pgdata:
```

**Step 2: Create backend Dockerfile**

Create `backend/Dockerfile`:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf2.0-0 \
    libffi-dev libcairo2 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Step 3: Verify it starts**

```bash
docker compose up -d postgres redis
cd backend && alembic upgrade head
cd .. && docker compose up backend celery-worker
```

**Step 4: Commit**

```bash
git add docker-compose.yml backend/Dockerfile
git commit -m "feat: add Docker Compose for local development"
```

---

## Task 21: End-to-End Smoke Test

**Files:**
- None (manual verification)

**Step 1: Start all services**

```bash
docker compose up -d
cd frontend && npm run dev
```

**Step 2: Manual test flow**

1. Visit http://localhost:3000 — landing page loads
2. Sign up with email/password
3. Log in
4. Go to /create — upload a photo, enter name/age, pick moral
5. Click "Create My Book"
6. Redirected to /books/{id} — see progress bar
7. Wait for generation to complete (~10-20 min)
8. View the finished book page by page
9. Download PDF

**Step 3: Fix any issues found**

**Step 4: Final commit**

```bash
git add -A
git commit -m "chore: final adjustments from end-to-end smoke test"
```

---

## Summary

| Task | Description | Estimated Steps |
|------|-------------|-----------------|
| 1 | Backend scaffolding | 8 |
| 2 | Database models + migrations | 10 |
| 3 | Auth service + endpoints | 8 |
| 4 | S3 storage service | 5 |
| 5 | Book CRUD endpoints | 6 |
| 6 | Pipeline state + story writer | 6 |
| 7 | Story editor node | 5 |
| 8 | Art director node | 4 |
| 9 | Image generator node (OpenAI) | 4 |
| 10 | Art critic node | 4 |
| 11 | PDF composer node | 4 |
| 12 | Assemble LangGraph pipeline | 4 |
| 13 | Celery task + generate endpoint | 4 |
| 14 | Photo upload endpoint | 4 |
| 15 | Frontend scaffolding | 7 |
| 16 | Auth pages (login + signup) | 5 |
| 17 | Create book page | 4 |
| 18 | Book viewer + progress | 6 |
| 19 | Landing page | 2 |
| 20 | Docker Compose | 4 |
| 21 | E2E smoke test | 4 |
