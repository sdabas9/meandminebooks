import json

import anthropic

from app.config import settings
from app.pipeline.state import BookPipelineState


def get_anthropic_client() -> anthropic.AsyncAnthropic:
    return anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)


async def story_writer_node(state: BookPipelineState) -> dict:
    client = get_anthropic_client()

    prompt = f"""Write a children's story for a {state['kid_age']}-year-old child named {state['kid_name']}.

The story must teach the moral of {state['moral']}.

The story should be 15-20 pages long. Each page should have 2-3 sentences appropriate for the child's age.

{state['kid_name']} is the main character of the story.

Return ONLY a JSON array of objects with "page_number" and "text" keys. No other text.

Example format:
[
  {{"page_number": 1, "text": "Once upon a time..."}},
  {{"page_number": 2, "text": "The next day..."}}
]"""

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = response.content[0].text
    pages = json.loads(raw_text)

    return {
        "story_pages": pages,
        "current_step": "story_editor",
    }
