import logging

from app.config import Settings
from app.pipeline.checkpoint import save_checkpoint
from app.pipeline.llm import generate_image
from app.pipeline.prompts import load_prompt
from app.pipeline.state import BookPipelineState
from app.services.storage import StorageService

logger = logging.getLogger(__name__)


def get_storage_service() -> StorageService:
    return StorageService()


async def image_generator_node(state: BookPipelineState) -> dict:
    storage = get_storage_service()
    settings = Settings()

    # Download kid's photo once to use as reference for consistency
    photo_bytes = await storage.download_file(state["photo_url"])

    # Download generator style reference if configured
    gen_style_bytes: bytes | None = None
    if settings.generator_style_reference_url:
        try:
            gen_style_bytes = await storage.download_file(settings.generator_style_reference_url)
            logger.info("Loaded generator style reference from %s", settings.generator_style_reference_url)
        except Exception:
            logger.warning("Failed to download generator style reference, continuing without it")

    page_characters = state.get("page_characters", [])
    char_refs: dict[str, str] = dict(state.get("character_reference_images", {}))

    raw_image_urls = []
    logs = list(state.get("model_logs", []))
    for i, art_prompt in enumerate(state["image_prompts"]):
        page_num = i + 1

        # Skip pages that already have raw images (for retry/resume)
        if i < len(state["raw_image_urls"]) and state["raw_image_urls"][i]:
            raw_image_urls.append(state["raw_image_urls"][i])
            continue

        # In test mode, only generate images for first N pages
        if settings.test_image_limit and i >= settings.test_image_limit:
            raw_image_urls.append("")
            continue

        # Collect labeled reference images: (label, bytes) pairs
        reference_images: list[tuple[str, bytes]] = []
        if gen_style_bytes:
            reference_images.append(("STYLE REFERENCE — match this visual style, color palette, and rendering technique", gen_style_bytes))
        reference_images.append((f"REFERENCE PHOTO OF {state['kid_name'].upper()} — match face, hair, skin tone, build", photo_bytes))
        characters_on_page = page_characters[i] if i < len(page_characters) else []
        ref_char_names = []

        for char_name in characters_on_page:
            if char_name in char_refs:
                try:
                    char_img = await storage.download_file(char_refs[char_name])
                    reference_images.append((f"CHARACTER '{char_name}' — match this character's appearance exactly", char_img))
                    ref_char_names.append(char_name)
                except Exception:
                    logger.warning("Failed to download ref for %s, skipping", char_name)

        if ref_char_names:
            logger.info("Page %d: passing character refs for %s", page_num, ref_char_names)

        full_prompt = load_prompt(
            "image_generator",
            art_director_prompt=art_prompt,
            kid_name=state["kid_name"],
            kid_age=state["kid_age"],
            kid_gender=state["kid_gender"],
            character_description=state.get("character_description") or "",
        )

        image_bytes, model_id = await generate_image(full_prompt, reference_images)

        logs.append({
            "step": f"image_generator_page_{page_num}",
            "model": model_id,
            "input": full_prompt,
            "output": f"[image {'generated' if image_bytes else 'failed'}] refs={ref_char_names}",
        })

        if not image_bytes:
            raw_image_urls.append("")
            continue

        url = await storage.upload_file(
            file_content=image_bytes,
            filename=f"page_{page_num}_raw.png",
            content_type="image/png",
            folder="books/images",
        )
        raw_image_urls.append(url)

        # Track first appearance of characters on this page
        for char_name in characters_on_page:
            if char_name not in char_refs:
                char_refs[char_name] = url
                logger.info("Page %d: first appearance of '%s', stored as reference", page_num, char_name)

        # Save checkpoint after each image so frontend can show progress
        if "book_id" in state:
            await save_checkpoint(state["book_id"], {
                **state,
                "raw_image_urls": raw_image_urls,
                "character_reference_images": char_refs,
                "model_logs": logs,
                "current_step": "image_generator",
            })

    return {
        "raw_image_urls": raw_image_urls,
        "character_reference_images": char_refs,
        "model_logs": logs,
        "current_step": "image_illustrator",
    }
