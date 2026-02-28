import io
import logging
import tempfile

from fpdf import FPDF

from app.config import Settings
from app.pipeline.nodes.image_generator import get_storage_service
from app.pipeline.state import BookPipelineState

logger = logging.getLogger(__name__)


def _sanitize_text(text: str) -> str:
    """Replace unicode characters that Helvetica can't render."""
    replacements = {
        "\u2018": "'", "\u2019": "'",   # smart single quotes
        "\u201c": '"', "\u201d": '"',   # smart double quotes
        "\u2013": "-", "\u2014": "-",   # en-dash, em-dash
        "\u2026": "...",                 # ellipsis
        "\u00a0": " ",                   # non-breaking space
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    # Strip any remaining non-latin1 characters
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _place_image_from_bytes(pdf: FPDF, data: bytes, x: float, y: float, w: float) -> str:
    """Write image bytes to a temp file and place it on the PDF. Returns the temp path."""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    pdf.image(tmp_path, x=x, y=y, w=w)
    return tmp_path


def generate_pdf_bytes(kid_name: str, theme: str, pages: list[dict], image_data: list[bytes], image_prompts: list[str]) -> bytes:
    """Generate a PDF from story pages and images using fpdf2."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)

    # Cover page
    pdf.add_page()
    pdf.set_fill_color(102, 126, 234)
    pdf.rect(0, 0, 210, 297, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 36)
    pdf.set_y(100)
    pdf.cell(0, 20, _sanitize_text(f"{kid_name}'s Adventure"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 20)
    pdf.cell(0, 15, _sanitize_text(f"A story about {theme}"), align="C")

    # Story pages
    for i, page in enumerate(pages):
        pdf.add_page()
        pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(0, 0, 0)

        has_image = i < len(image_data) and image_data[i]

        if has_image:
            # Render actual image
            _place_image_from_bytes(pdf, image_data[i], x=30, y=10, w=150)
            text_y = 200
        else:
            # Show image prompt placeholder
            pdf.set_fill_color(245, 245, 245)
            pdf.rect(15, 10, 180, 120, "F")
            pdf.set_draw_color(200, 200, 200)
            pdf.rect(15, 10, 180, 120, "D")

            pdf.set_y(15)
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(150, 150, 150)
            pdf.cell(0, 6, f"[Image Prompt - Page {i + 1}]", align="C", new_x="LMARGIN", new_y="NEXT")

            pdf.set_x(20)
            pdf.set_font("Helvetica", "I", 8)
            prompt_text = image_prompts[i] if i < len(image_prompts) else ""
            pdf.multi_cell(170, 5, _sanitize_text(prompt_text), align="L")

            pdf.set_text_color(0, 0, 0)
            text_y = 140

        # Story text
        pdf.set_y(text_y)
        pdf.set_font("Helvetica", "", 16)
        pdf.multi_cell(0, 10, _sanitize_text(page["text"]), align="C")

    buf = io.BytesIO()
    pdf.output(buf)
    return buf.getvalue()


def generate_debug_pdf_bytes(
    kid_name: str,
    theme: str,
    pages: list[dict],
    image_data: list[bytes | None],
    image_prompts: list[str],
    kid_photo_data: bytes | None,
    style_ref_data: bytes | None,
    char_ref_data: dict[str, bytes],
    raw_image_data: list[bytes | None],
    page_characters: list[list[str]],
) -> bytes:
    """Generate a debug PDF with all reference images visible on each page."""
    # A4 landscape: 297mm x 210mm
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)

    # Cover page
    pdf.add_page()
    pdf.set_fill_color(102, 126, 234)
    pdf.rect(0, 0, 297, 210, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 36)
    pdf.set_y(70)
    pdf.cell(0, 20, _sanitize_text(f"{kid_name}'s Adventure"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 20)
    pdf.cell(0, 15, _sanitize_text(f"A story about {theme}"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "I", 14)
    pdf.set_y(120)
    pdf.cell(0, 10, "DEBUG MODE", align="C")

    thumb_w = 35  # thumbnail width in mm
    thumb_h = 35  # approximate thumbnail height
    label_h = 12  # space for label text below thumbnail
    final_w = 60  # final image width

    for i, page in enumerate(pages):
        pdf.add_page()
        pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(0, 0, 0)

        # Page header
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_xy(10, 5)
        pdf.cell(0, 8, f"Page {i + 1}", new_x="LMARGIN", new_y="NEXT")

        # Reference images row — start at y=16
        ref_y = 16
        ref_x = 10

        # 1) Kid photo
        if kid_photo_data:
            _place_image_from_bytes(pdf, kid_photo_data, x=ref_x, y=ref_y, w=thumb_w)
            pdf.set_font("Helvetica", "", 6)
            pdf.set_text_color(100, 100, 100)
            pdf.set_xy(ref_x, ref_y + thumb_h + 1)
            pdf.cell(thumb_w, 4, _sanitize_text(f"Kid Photo: {kid_name}"), align="C")
            ref_x += thumb_w + 5

        # 2) Character reference images for this page
        chars_on_page = page_characters[i] if i < len(page_characters) else []
        for char_name in chars_on_page:
            char_data = char_ref_data.get(char_name)
            if char_data:
                _place_image_from_bytes(pdf, char_data, x=ref_x, y=ref_y, w=thumb_w)
                pdf.set_font("Helvetica", "", 6)
                pdf.set_text_color(100, 100, 100)
                pdf.set_xy(ref_x, ref_y + thumb_h + 1)
                label = char_name if len(char_name) <= 20 else char_name[:18] + ".."
                pdf.cell(thumb_w, 4, _sanitize_text(f"Char Ref: {label}"), align="C")
                ref_x += thumb_w + 5

        # 3) Style reference
        if style_ref_data:
            _place_image_from_bytes(pdf, style_ref_data, x=ref_x, y=ref_y, w=thumb_w)
            pdf.set_font("Helvetica", "", 6)
            pdf.set_text_color(100, 100, 100)
            pdf.set_xy(ref_x, ref_y + thumb_h + 1)
            pdf.cell(thumb_w, 4, "Style Reference", align="C")
            ref_x += thumb_w + 5

        # 4) Raw image (pre-illustration)
        raw = raw_image_data[i] if i < len(raw_image_data) else None
        if raw:
            _place_image_from_bytes(pdf, raw, x=ref_x, y=ref_y, w=thumb_w)
            pdf.set_font("Helvetica", "", 6)
            pdf.set_text_color(100, 100, 100)
            pdf.set_xy(ref_x, ref_y + thumb_h + 1)
            pdf.cell(thumb_w, 4, "Raw (pre-illustration)", align="C")
            ref_x += thumb_w + 5

        # 5) Final illustrated image (larger)
        final_data = image_data[i] if i < len(image_data) else None
        if final_data:
            final_x = max(ref_x + 5, 220)  # position toward the right
            _place_image_from_bytes(pdf, final_data, x=final_x, y=ref_y, w=final_w)
            pdf.set_font("Helvetica", "B", 7)
            pdf.set_text_color(0, 120, 0)
            pdf.set_xy(final_x, ref_y + thumb_h + 1)
            pdf.cell(final_w, 4, "Final Illustrated", align="C")

        # Story text at bottom
        text_y = ref_y + thumb_h + label_h + 8
        pdf.set_xy(10, text_y)
        pdf.set_font("Helvetica", "", 7)
        pdf.set_text_color(150, 150, 150)
        prompt_text = image_prompts[i] if i < len(image_prompts) else ""
        if prompt_text:
            pdf.multi_cell(277, 4, _sanitize_text(f"Prompt: {prompt_text}"), align="L")

        pdf.set_xy(10, pdf.get_y() + 2)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 12)
        pdf.multi_cell(277, 7, _sanitize_text(page["text"]), align="L")

    buf = io.BytesIO()
    pdf.output(buf)
    return buf.getvalue()


async def _download_or_none(storage, url: str | None) -> bytes | None:
    """Download a file from storage, returning None if URL is empty or download fails."""
    if not url:
        return None
    try:
        return await storage.download_file(url)
    except Exception as e:
        logger.warning("Failed to download %s: %s", url, e)
        return None


async def pdf_composer_node(state: BookPipelineState) -> dict:
    storage = get_storage_service()

    # Download final illustrated images
    image_data: list[bytes | None] = []
    for url in state["image_urls"]:
        image_data.append(await _download_or_none(storage, url))

    settings = Settings()
    if settings.debug_pdf:
        # Download all reference images for debug mode
        kid_photo_data = await _download_or_none(storage, state.get("photo_url"))
        style_ref_data = await _download_or_none(storage, settings.style_reference_url)

        char_ref_data: dict[str, bytes] = {}
        for char_name, char_url in (state.get("character_reference_images") or {}).items():
            data = await _download_or_none(storage, char_url)
            if data:
                char_ref_data[char_name] = data

        raw_image_data: list[bytes | None] = []
        for url in (state.get("raw_image_urls") or []):
            raw_image_data.append(await _download_or_none(storage, url))

        pdf_bytes = generate_debug_pdf_bytes(
            kid_name=state["kid_name"],
            theme=state["theme"],
            pages=state["story_pages"],
            image_data=image_data,
            image_prompts=state["image_prompts"],
            kid_photo_data=kid_photo_data,
            style_ref_data=style_ref_data,
            char_ref_data=char_ref_data,
            raw_image_data=raw_image_data,
            page_characters=state.get("page_characters") or [],
        )
    else:
        pdf_bytes = generate_pdf_bytes(
            kid_name=state["kid_name"],
            theme=state["theme"],
            pages=state["story_pages"],
            image_data=image_data,
            image_prompts=state["image_prompts"],
        )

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
