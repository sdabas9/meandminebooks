from pathlib import Path

from pydantic_settings import BaseSettings

_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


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

    cors_origins: str = "http://localhost:3000,http://localhost:3004"

    storage_backend: str = "local"  # "local" or "s3"
    local_storage_path: str = "uploads"
    local_storage_url: str = "http://localhost:8000/files"

    # API keys
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    google_api_key: str = ""

    # Model configuration
    # Story model: "openai" or "anthropic"
    story_model_provider: str = "openai"
    # Model IDs per provider
    openai_story_model: str = "gpt-5.2"
    anthropic_story_model: str = "claude-sonnet-4-20250514"

    # Vision model (character sheet): "google", "openai", or "anthropic"
    vision_model_provider: str = "google"
    google_vision_model: str = "gemini-3-pro-image-preview"

    # Image model: "google", "google_nano_banana", or "openai"
    image_model_provider: str = "google"
    # Model IDs per provider
    google_image_model: str = "gemini-3-pro-image-preview"
    google_nano_banana_image_model: str = "gemini-3.1-flash-image-preview"
    openai_image_model: str = "gpt-image-1"

    # Style reference image URLs (uploaded via admin)
    generator_style_reference_url: str = ""  # step 1: image generator
    style_reference_url: str = ""            # step 2: image illustrator

    # Story writer style: sensory | structured | whimsical | custom
    story_writer_style: str = "structured"

    # Testing
    test_image_limit: int = 2  # 0 = generate all images
    debug_pdf: bool = False  # True = generate debug PDF with all reference images
    google_max_retries: int = 3  # number of attempts for Google API calls

    class Config:
        env_file = _ENV_FILE


settings = Settings()
