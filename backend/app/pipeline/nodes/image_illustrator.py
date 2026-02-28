import io
import logging
import math

from PIL import Image

from app.config import Settings
from app.pipeline.checkpoint import save_checkpoint
from app.pipeline.llm import illustrate_image
from app.pipeline.prompts import load_prompt
from app.pipeline.state import BookPipelineState
from app.services.storage import StorageService

logger = logging.getLogger(__name__)

BATCH_SIZE = 16  # max panels per grid (4x4)


def get_storage_service() -> StorageService:
    return StorageService()


def _compose_grid(images: list[bytes]) -> tuple[bytes, int, int]:
    """Arrange images into a square-ish grid. Returns (grid_png_bytes, cols, rows)."""
    n = len(images)
    cols = math.ceil(math.sqrt(n))
    rows = math.ceil(n / cols)

    pil_imgs = [Image.open(io.BytesIO(b)).convert("RGBA") for b in images]
    # Use first image dimensions as cell size
    cell_w, cell_h = pil_imgs[0].size

    grid = Image.new("RGBA", (cols * cell_w, rows * cell_h), (255, 255, 255, 255))
    for idx, img in enumerate(pil_imgs):
        r, c = divmod(idx, cols)
        # Resize to uniform cell size if needed
        if img.size != (cell_w, cell_h):
            img = img.resize((cell_w, cell_h))
        grid.paste(img, (c * cell_w, r * cell_h))

    buf = io.BytesIO()
    grid.save(buf, format="PNG")
    return buf.getvalue(), cols, rows


def _split_grid(grid_bytes: bytes, cols: int, rows: int, count: int) -> list[bytes]:
    """Split a grid image back into individual panels."""
    grid = Image.open(io.BytesIO(grid_bytes))
    cell_w = grid.width // cols
    cell_h = grid.height // rows

    panels: list[bytes] = []
    for idx in range(count):
        r, c = divmod(idx, cols)
        box = (c * cell_w, r * cell_h, (c + 1) * cell_w, (r + 1) * cell_h)
        panel = grid.crop(box)
        buf = io.BytesIO()
        panel.save(buf, format="PNG")
        panels.append(buf.getvalue())
    return panels


async def image_illustrator_node(state: BookPipelineState) -> dict:
    storage = get_storage_service()

    settings = Settings()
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

    # Collect all raw images that need illustration
    raw_entries: list[tuple[int, bytes]] = []  # (page_index, image_bytes)
    image_urls = list(state.get("image_urls") or [])
    # Pad to match raw_image_urls length
    while len(image_urls) < len(state["raw_image_urls"]):
        image_urls.append("")

    for i, raw_url in enumerate(state["raw_image_urls"]):
        # Skip pages that already have illustrated images (resume support)
        if image_urls[i]:
            continue
        # Skip empty raw images
        if not raw_url:
            continue
        try:
            raw_bytes = await storage.download_file(raw_url)
            raw_entries.append((i, raw_bytes))
        except Exception:
            logger.warning("Failed to download raw image for page %d, skipping", i + 1)

    if not raw_entries:
        logger.info("No raw images to illustrate")
        return {
            "image_urls": image_urls,
            "current_step": "pdf_composer",
        }

    # Process in batches
    logs = list(state.get("model_logs", []))
    for batch_start in range(0, len(raw_entries), BATCH_SIZE):
        batch = raw_entries[batch_start:batch_start + BATCH_SIZE]
        batch_indices = [idx for idx, _ in batch]
        batch_images = [img for _, img in batch]
        page_nums = [idx + 1 for idx in batch_indices]

        logger.info("Illustrating batch of %d pages: %s", len(batch), page_nums)

        # Compose raw images into a grid
        grid_bytes, cols, rows = _compose_grid(batch_images)

        # Pick output size based on grid: 4x4=4K, 2x2=2K, 1x1=1K
        grid_dim = max(cols, rows)
        if grid_dim >= 4:
            output_size = "4K"
        elif grid_dim >= 2:
            output_size = "2K"
        else:
            output_size = "1K"

        # Build reference images for the illustrator
        reference_images: list[tuple[str, bytes]] = [
            ("STYLE REFERENCE — match this illustration style exactly", style_ref_bytes),
            (f"RAW IMAGE GRID — {cols}x{rows} grid, redraw every panel in the style above", grid_bytes),
        ]

        illustrated_grid, model_id = await illustrate_image(prompt, reference_images, image_size=output_size)

        logs.append({
            "step": f"image_illustrator_batch_{page_nums}",
            "model": model_id,
            "input": prompt,
            "output": f"[grid {'illustrated' if illustrated_grid else 'failed'}] pages={page_nums}",
        })

        if not illustrated_grid:
            # Fall back to raw images for this batch
            logger.warning("Batch illustration failed for pages %s, using raw images", page_nums)
            for idx, raw_bytes in batch:
                url = await storage.upload_file(
                    file_content=raw_bytes,
                    filename=f"page_{idx + 1}.png",
                    content_type="image/png",
                    folder="books/images",
                )
                image_urls[idx] = url
        else:
            # Split grid back into individual panels
            panels = _split_grid(illustrated_grid, cols, rows, len(batch))
            for (idx, _), panel_bytes in zip(batch, panels):
                url = await storage.upload_file(
                    file_content=panel_bytes,
                    filename=f"page_{idx + 1}.png",
                    content_type="image/png",
                    folder="books/images",
                )
                image_urls[idx] = url
                logger.info("Page %d: illustrated successfully", idx + 1)

        # Save checkpoint after each batch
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
