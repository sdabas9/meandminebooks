import json

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings


async def save_checkpoint(book_id: str, state: dict):
    """Save pipeline state to the database for resume on failure."""
    checkpoint = {
        "story_text": state.get("story_text", ""),
        "story_pages": state.get("story_pages", []),
        "editor_feedback": state.get("editor_feedback"),
        "character_description": state.get("character_description"),
        "page_characters": state.get("page_characters", []),
        "character_reference_images": state.get("character_reference_images", {}),
        "image_prompts": state.get("image_prompts", []),
        "raw_image_urls": state.get("raw_image_urls", []),
        "image_urls": state.get("image_urls", []),
        "model_logs": state.get("model_logs", []),
        "revision_count": state.get("revision_count", 0),
        "current_step": state.get("current_step", ""),
        "pdf_url": state.get("pdf_url"),
    }
    engine = create_async_engine(Settings().database_url, pool_size=1)
    try:
        async with engine.begin() as conn:
            await conn.execute(
                text("UPDATE books SET pipeline_state = :state WHERE id = :id"),
                {"state": json.dumps(checkpoint), "id": book_id},
            )
    finally:
        await engine.dispose()
