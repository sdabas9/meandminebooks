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
    async with SessionLocal() as db:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one()
        book.status = BookStatus.GENERATING
        await db.commit()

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
        "pdf_url": None,
    }

    final_state = await pipeline.ainvoke(initial_state)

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
