"""Centralized LLM client for story generation nodes.

Switch providers by changing STORY_MODEL_PROVIDER and IMAGE_MODEL_PROVIDER in .env or config.
"""
import io

import anthropic
from google import genai
from google.genai import types
from openai import AsyncOpenAI
from PIL import Image

from app.config import Settings


# ── Story / text completion ──────────────────────────────────────────

async def story_completion(prompt: str, max_tokens: int = 4096) -> tuple[str, str]:
    """Run a text completion. Returns (response_text, model_id)."""
    settings = Settings()
    provider = settings.story_model_provider

    if provider == "openai":
        model_id = settings.openai_story_model
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        response = await client.chat.completions.create(
            model=model_id,
            max_completion_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content, model_id

    elif provider == "anthropic":
        model_id = settings.anthropic_story_model
        client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        response = await client.messages.create(
            model=model_id,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text, model_id

    else:
        raise ValueError(f"Unknown story model provider: {provider}")


# ── Vision completion (text + image input) ───────────────────────────

async def vision_completion(prompt: str, image_bytes: bytes, max_tokens: int = 1024) -> tuple[str, str]:
    """Run a vision completion. Returns (response_text, model_id)."""
    import base64
    settings = Settings()
    provider = settings.vision_model_provider

    if provider == "google":
        model_id = settings.google_vision_model
        text = _vision_google(prompt, image_bytes)
        return text, model_id

    elif provider == "openai":
        model_id = settings.openai_story_model
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        b64 = base64.b64encode(image_bytes).decode()
        response = await client.chat.completions.create(
            model=model_id,
            max_completion_tokens=max_tokens,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
            ]}],
        )
        return response.choices[0].message.content, model_id

    elif provider == "anthropic":
        model_id = settings.anthropic_story_model
        client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        b64 = base64.b64encode(image_bytes).decode()
        response = await client.messages.create(
            model=model_id,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}},
                {"type": "text", "text": prompt},
            ]}],
        )
        return response.content[0].text, model_id

    else:
        raise ValueError(f"Unknown vision model provider: {provider}")


def _vision_google(prompt: str, image_bytes: bytes) -> str:
    """Analyze image using Gemini."""
    import time
    settings = Settings()
    max_attempts = settings.google_max_retries
    client = genai.Client(
        api_key=settings.google_api_key,
        http_options=types.HttpOptions(timeout=120_000),
    )
    reference_image = Image.open(io.BytesIO(image_bytes))

    for attempt in range(max_attempts):
        try:
            response = client.models.generate_content(
                model=settings.google_vision_model,
                contents=[prompt, reference_image],
                config=types.GenerateContentConfig(
                    response_modalities=["TEXT"],
                ),
            )
            return response.text
        except Exception as e:
            if "502" in str(e) or "503" in str(e) or "UNAVAILABLE" in str(e) or "Bad Gateway" in str(e) or "timeout" in str(e).lower():
                if attempt < max_attempts - 1:
                    time.sleep(10 * (attempt + 1))
                    continue
            raise
    return ""


# ── Image generation ─────────────────────────────────────────────────

async def generate_image(prompt: str, reference_images: list[tuple[str, bytes]]) -> tuple[bytes | None, str]:
    """Generate an image. Returns (image_bytes_or_None, model_id).

    reference_images: list of (label, image_bytes) pairs — e.g.
    [("STYLE REFERENCE ...", bytes), ("REFERENCE PHOTO OF KID ...", bytes), ...]
    """
    settings = Settings()
    provider = settings.image_model_provider

    if provider == "google":
        model_id = settings.google_image_model
        img = _generate_image_google(prompt, reference_images, model_id)
        return img, model_id

    elif provider == "google_nano_banana":
        model_id = settings.google_nano_banana_image_model
        img = _generate_image_google(prompt, reference_images, model_id)
        return img, model_id

    elif provider == "openai":
        model_id = settings.openai_image_model
        img = await _generate_image_openai(prompt, reference_images)
        return img, model_id

    else:
        raise ValueError(f"Unknown image model provider: {provider}")


def _generate_image_google(prompt: str, reference_images: list[tuple[str, bytes]], model_override: str | None = None, image_size: str = "1K") -> bytes | None:
    """Generate image using Gemini."""
    import time
    settings = Settings()
    max_attempts = settings.google_max_retries
    client = genai.Client(
        api_key=settings.google_api_key,
        http_options=types.HttpOptions(timeout=120_000),
    )
    # Interleave text labels with images so the model knows what each one is
    contents: list = [prompt]
    for label, img_bytes in reference_images:
        contents.append(f"\n[{label}]")
        contents.append(Image.open(io.BytesIO(img_bytes)))

    active_model = model_override or settings.google_image_model
    for attempt in range(max_attempts):
        try:
            response = client.models.generate_content(
                model=active_model,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"],
                    image_config=types.ImageConfig(
                        aspect_ratio="1:1",
                        image_size=image_size,
                    ),
                ),
            )

            for part in response.parts:
                if part.inline_data and part.inline_data.mime_type.startswith("image/"):
                    return part.inline_data.data
            return None
        except Exception as e:
            if "502" in str(e) or "503" in str(e) or "UNAVAILABLE" in str(e) or "Bad Gateway" in str(e):
                if attempt < max_attempts - 1:
                    time.sleep(10 * (attempt + 1))
                    continue
            raise
    return None


def _composite_reference_grid(labeled_images: list[tuple[str, bytes]]) -> tuple[bytes, str]:
    """Tile reference images into a single grid image for OpenAI.

    Returns (grid_png_bytes, grid_description) where grid_description
    maps grid positions to labels so the prompt can reference them.
    """
    import math
    pil_imgs = [Image.open(io.BytesIO(b)).convert("RGBA") for _, b in labeled_images]
    cell_size = 512
    pil_imgs = [img.resize((cell_size, cell_size)) for img in pil_imgs]

    cols = math.ceil(math.sqrt(len(pil_imgs)))
    rows = math.ceil(len(pil_imgs) / cols)
    grid = Image.new("RGBA", (cols * cell_size, rows * cell_size), (255, 255, 255, 0))

    descriptions = []
    for idx, (img, (label, _)) in enumerate(zip(pil_imgs, labeled_images)):
        r, c = divmod(idx, cols)
        grid.paste(img, (c * cell_size, r * cell_size))
        descriptions.append(f"  - Row {r+1}, Col {c+1}: {label}")

    buf = io.BytesIO()
    grid.save(buf, format="PNG")
    grid_desc = "REFERENCE IMAGE GRID LAYOUT:\n" + "\n".join(descriptions)
    return buf.getvalue(), grid_desc


async def _generate_image_openai(prompt: str, reference_images: list[tuple[str, bytes]]) -> bytes | None:
    """Generate image using OpenAI gpt-image-1."""
    import base64
    settings = Settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    if len(reference_images) == 1:
        composite = reference_images[0][1]  # just the bytes
        grid_desc = ""
    else:
        composite, grid_desc = _composite_reference_grid(reference_images)

    # Append grid layout description to prompt so model knows what each cell is
    full_prompt = prompt
    if grid_desc:
        full_prompt = f"{prompt}\n\n{grid_desc}"

    photo_file = io.BytesIO(composite)
    photo_file.name = "reference.png"

    response = await client.images.edit(
        model=settings.openai_image_model,
        image=photo_file,
        prompt=full_prompt,
        size="1024x1024",
    )

    return base64.b64decode(response.data[0].b64_json)


# ── Image illustration (style transfer) ──────────────────────────────

async def illustrate_image(prompt: str, reference_images: list[tuple[str, bytes]], image_size: str = "1K") -> tuple[bytes | None, str]:
    """Re-render an image in a target style. Returns (image_bytes_or_None, model_id).

    reference_images: list of (label, image_bytes) pairs — e.g.
    [("STYLE REFERENCE ...", bytes), ("RAW IMAGE ...", bytes)]
    image_size: output resolution — "1K", "2K", or "4K" (Google only)
    """
    settings = Settings()
    provider = settings.image_model_provider

    if provider == "google":
        model_id = settings.google_image_model
        img = _generate_image_google(prompt, reference_images, model_id, image_size=image_size)
        return img, model_id

    elif provider == "google_nano_banana":
        model_id = settings.google_nano_banana_image_model
        img = _generate_image_google(prompt, reference_images, model_id, image_size=image_size)
        return img, model_id

    elif provider == "openai":
        model_id = settings.openai_image_model
        img = await _generate_image_openai(prompt, reference_images)
        return img, model_id

    else:
        raise ValueError(f"Unknown image model provider: {provider}")
