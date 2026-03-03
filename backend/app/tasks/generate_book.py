import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.celery_app import celery_app
from app.config import Settings
from app.pipeline.graph import run_pipeline
from app.pipeline.state import BookPipelineState
from app.models.book import Book, BookPage, BookStatus


def _make_session():
    """Create a fresh engine+session for each task to avoid connection conflicts."""
    engine = create_async_engine(Settings().database_url, pool_size=2)
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


STEP_ORDER = ["story_writer", "story_editor", "story_rewriter", "art_director", "character_sheet", "image_generator", "image_illustrator", "pdf_composer", "done"]


@celery_app.task(bind=True, max_retries=1, acks_late=True, reject_on_worker_lost=True)
def generate_book_task(self, book_id: str, photo_url: str):
    """Run the full book generation pipeline as a Celery task."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        # Reload admin config from DB so changes take effect without worker restart
        from app.config_db import load_config_into_env
        loop.run_until_complete(load_config_into_env())

        loop.run_until_complete(_run_pipeline(book_id, photo_url))
    except Exception as exc:
        loop.run_until_complete(_mark_failed(book_id, str(exc)))
        raise
    finally:
        loop.close()


async def _run_pipeline(book_id: str, photo_url: str):
    TaskSession = _make_session()
    async with TaskSession() as db:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one()
        book.status = BookStatus.GENERATING
        await db.commit()

        # Check for saved checkpoint
        saved = book.pipeline_state

    if saved and saved.get("current_step") and saved["current_step"] != "story_writer":
        # Resume from checkpoint — restore saved state
        initial_state: BookPipelineState = {
            "book_id": book_id,
            "kid_name": book.kid_name,
            "kid_age": book.kid_age,
            "kid_gender": book.kid_gender,
            "theme": book.theme.value,
            "setting": book.setting or "",
            "objects": book.objects or "",
            "photo_url": photo_url,
            "story_text": saved.get("story_text", ""),
            "story_pages": saved.get("story_pages", []),
            "editor_feedback": saved.get("editor_feedback"),
            "character_description": saved.get("character_description"),
            "page_characters": saved.get("page_characters", []),
            "character_reference_images": saved.get("character_reference_images", {}),
            "image_prompts": saved.get("image_prompts", []),
            "raw_image_urls": saved.get("raw_image_urls", []),
            "image_urls": saved.get("image_urls", []),
            "model_logs": saved.get("model_logs", []),
            "revision_count": saved.get("revision_count", 0),
            "retry_counts": {},
            "current_step": saved["current_step"],
            "error": None,
            "pdf_url": saved.get("pdf_url"),
        }
    else:
        # Fresh start
        initial_state: BookPipelineState = {
            "book_id": book_id,
            "kid_name": book.kid_name,
            "kid_age": book.kid_age,
            "kid_gender": book.kid_gender,
            "theme": book.theme.value,
            "setting": book.setting or "",
            "objects": book.objects or "",
            "photo_url": photo_url,
            "story_text": "",
            "story_pages": [],
            "editor_feedback": None,
            "character_description": None,
            "page_characters": [],
            "character_reference_images": {},
            "image_prompts": [],
            "raw_image_urls": [],
            "image_urls": [],
            "model_logs": [],
            "revision_count": 0,
            "retry_counts": {},
            "current_step": "story_writer",
            "error": None,
            "pdf_url": None,
        }

    final_state = await run_pipeline(initial_state)

    async with TaskSession() as db:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one()
        book.status = BookStatus.COMPLETED
        book.pdf_url = final_state.get("pdf_url")
        # Keep model_logs for admin visibility, clear the rest
        book.pipeline_state = {"model_logs": final_state.get("model_logs", [])}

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
    FailSession = _make_session()
    async with FailSession() as db:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one()
        book.status = BookStatus.FAILED
        await db.commit()
