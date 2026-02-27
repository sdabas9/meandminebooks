import logging

from app.config import settings
from app.pipeline.checkpoint import save_checkpoint
from app.pipeline.llm import illustrate_image
from app.pipeline.prompts import load_prompt
from app.pipeline.state import BookPipelineState
from app.services.storage import StorageService

logger = logging.getLogger(__name__)


def get_storage_service() -> StorageService:
    return StorageService()


async def image_illustrator_node(state: BookPipelineState) -> dict:
    storage = get_storage_service()

    # If no style reference configured, pass raw images through unchanged
    if not settings.style_reference_url:
        logger.info("No style reference configured, passing raw images through")
        return {
            "image_urls": list(state["raw_image_urls"]),
            "current_step": "pdf_composer",
        }

    # Download style reference once
    try:
        style_ref_bytes = await storage.download_file(settings.style_reference_url)
        logger.info("Loaded style reference image from %s", settings.style_reference_url)
    except Exception:
        logger.warning("Failed to download style reference, passing raw images through")
        return {
            "image_urls": list(state["raw_image_urls"]),
            "current_step": "pdf_composer",
        }

    prompt = load_prompt("image_illustrator")

    image_urls = []
    logs = list(state.get("model_logs", []))
    for i, raw_url in enumerate(state["raw_image_urls"]):
        page_num = i + 1

        # Skip pages that already have illustrated images (resume support)
        if i < len(state["image_urls"]) and state["image_urls"][i]:
            image_urls.append(state["image_urls"][i])
            continue

        # Skip empty raw images
        if not raw_url:
            image_urls.append("")
            continue

        # Download the raw image
        try:
            raw_image_bytes = await storage.download_file(raw_url)
        except Exception:
            logger.warning("Failed to download raw image for page %d, skipping", page_num)
            image_urls.append("")
            continue

        # Build labeled reference images for the illustrator
        reference_images: list[tuple[str, bytes]] = [
            ("STYLE REFERENCE — match this illustration style exactly", style_ref_bytes),
            ("RAW IMAGE — redraw this scene in the style above", raw_image_bytes),
        ]

        illustrated_bytes, model_id = await illustrate_image(prompt, reference_images)

        logs.append({
            "step": f"image_illustrator_page_{page_num}",
            "model": model_id,
            "input": prompt,
            "output": f"[image {'illustrated' if illustrated_bytes else 'failed'}]",
        })

        if not illustrated_bytes:
            # Fall back to raw image if illustration fails
            image_urls.append(raw_url)
            logger.warning("Illustration failed for page %d, using raw image", page_num)
            continue

        url = await storage.upload_file(
            file_content=illustrated_bytes,
            filename=f"page_{page_num}.png",
            content_type="image/png",
            folder="books/images",
        )
        image_urls.append(url)
        logger.info("Page %d: illustrated successfully", page_num)

        # Save checkpoint after each image so frontend can show progress
        if "book_id" in state:
            await save_checkpoint(state["book_id"], {
                **state,
                "image_urls": image_urls,
                "model_logs": logs,
                "current_step": "image_illustrator",
            })

    return {
        "image_urls": image_urls,
        "model_logs": logs,
        "current_step": "pdf_composer",
    }
