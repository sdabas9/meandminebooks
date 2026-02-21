import json

from app.pipeline.nodes.story_writer import get_anthropic_client
from app.pipeline.state import BookPipelineState


async def art_director_node(state: BookPipelineState) -> dict:
    client = get_anthropic_client()

    story_text = "\n".join(
        f"Page {p['page_number']}: {p['text']}" for p in state["story_pages"]
    )

    prompt = f"""You are an art director for a children's picture book. Create one image generation prompt per page.

The main character is a {state['kid_age']}-year-old child named {state['kid_name']}.

Story:
{story_text}

For each page, create a detailed prompt for a photorealistic image generator. Include:
- Scene description matching the page text
- Character description (the child as the main character)
- Setting, lighting, mood
- Art style: photorealistic children's book illustration
- Ensure visual consistency across all prompts

Return ONLY a JSON array of strings, one prompt per page. The array length must match the number of pages.

Example: ["prompt for page 1", "prompt for page 2"]"""

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    prompts = json.loads(response.content[0].text)

    return {
        "image_prompts": prompts,
        "current_step": "image_generator",
    }
