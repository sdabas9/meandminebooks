import json

from app.pipeline.nodes.story_writer import get_anthropic_client
from app.pipeline.state import BookPipelineState

MAX_RETRIES_PER_PAGE = 3


async def art_critic_node(state: BookPipelineState) -> dict:
    client = get_anthropic_client()

    evaluations = []
    for i, (prompt, url) in enumerate(zip(state["image_prompts"], state["image_urls"])):
        page_num = i + 1
        story_text = state["story_pages"][i]["text"]

        response = await client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": f"""Evaluate this children's book illustration.

Page text: "{story_text}"
Image prompt used: "{prompt}"

Check:
1. Does the image match the story text?
2. Is it appropriate for a children's book?
3. Is the quality acceptable?

Return JSON: {{"page_number": {page_num}, "approved": true/false, "reason": "..."}}"""},
                    {"type": "image", "source": {"type": "url", "url": url}},
                ],
            }],
        )

        evaluations.append(json.loads(response.content[0].text))

    rejected_pages = [e["page_number"] for e in evaluations if not e["approved"]]
    retry_counts = dict(state["retry_counts"])

    pages_over_limit = []
    for page_num in rejected_pages:
        retry_counts[page_num] = retry_counts.get(page_num, 0) + 1
        if retry_counts[page_num] >= MAX_RETRIES_PER_PAGE:
            pages_over_limit.append(page_num)

    rejected_pages = [p for p in rejected_pages if p not in pages_over_limit]

    if rejected_pages:
        image_urls = list(state["image_urls"])
        for page_num in rejected_pages:
            image_urls[page_num - 1] = ""
        return {
            "image_urls": image_urls,
            "retry_counts": retry_counts,
            "current_step": "image_generator",
        }

    return {
        "retry_counts": retry_counts,
        "current_step": "pdf_composer",
    }
