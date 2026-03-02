import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.config_db import load_config_into_env
from app.routers import admin, auth, books, health

app = FastAPI(title="meandminebooks API")


@app.on_event("startup")
async def startup():
    await load_config_into_env()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(books.router, prefix="/books", tags=["books"])
app.include_router(admin.router, prefix="/admin", tags=["admin"])

# Serve locally stored files in development
if settings.storage_backend == "local":
    uploads_path = os.path.abspath(settings.local_storage_path)
    os.makedirs(uploads_path, exist_ok=True)
    app.mount("/files", StaticFiles(directory=uploads_path), name="files")
