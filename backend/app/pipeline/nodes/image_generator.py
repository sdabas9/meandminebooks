import base64

from openai import AsyncOpenAI

from app.config import settings
from app.pipeline.state import BookPipelineState
from app.services.storage import StorageService


def get_openai_client() -> AsyncOpenAI:
    return AsyncOpenAI(api_key=settings.openai_api_key)


def get_storage_service() -> StorageService:
    return StorageService()


async def image_generator_node(state: BookPipelineState) -> dict:
    client = get_openai_client()
    storage = get_storage_service()

    image_urls = []
    for i, prompt in enumerate(state["image_prompts"]):
        page_num = i + 1

        # Skip pages that already have images (for retry scenarios)
        if i < len(state["image_urls"]) and state["image_urls"][i]:
            image_urls.append(state["image_urls"][i])
            continue

        full_prompt = (
            f"{prompt}\n\n"
            f"The main character is a {state['kid_age']}-year-old child named {state['kid_name']}. "
            f"Style: photorealistic children's book illustration, warm lighting, vibrant colors."
        )

        response = await client.images.generate(
            model="gpt-image-1",
            prompt=full_prompt,
            n=1,
            size="1024x1024",
            response_format="b64_json",
        )

        image_bytes = base64.b64decode(response.data[0].b64_json)
        url = await storage.upload_file(
            file_content=image_bytes,
            filename=f"page_{page_num}.png",
            content_type="image/png",
            folder="books/images",
        )
        image_urls.append(url)

    return {
        "image_urls": image_urls,
        "current_step": "art_critic",
    }
