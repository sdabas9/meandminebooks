import json

from app.pipeline.nodes.story_writer import get_anthropic_client
from app.pipeline.state import BookPipelineState


async def story_editor_node(state: BookPipelineState) -> dict:
    client = get_anthropic_client()

    story_text = "\n".join(
        f"Page {p['page_number']}: {p['text']}" for p in state["story_pages"]
    )

    prompt = f"""You are a children's book editor. Review this story for a {state['kid_age']}-year-old named {state['kid_name']}.

Moral the story should teach: {state['moral']}

Story:
{story_text}

Evaluate for:
1. Age-appropriateness of language
2. Whether the moral of {state['moral']} is clearly woven into the story
3. Story coherence and engagement
4. Appropriate length (15-20 pages, 2-3 sentences each)

Return ONLY a JSON object:
- "approved": true/false
- "feedback": string explaining issues (if not approved)
- "revised_pages": [] if approved, or the full revised page list if changes needed

Format: {{"approved": true/false, "feedback": "...", "revised_pages": []}}"""

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    result = json.loads(response.content[0].text)

    if result["approved"] or state["revision_count"] >= 2:
        return {
            "story_pages": result["revised_pages"] if result["revised_pages"] else state["story_pages"],
            "current_step": "art_director",
        }
    else:
        return {
            "story_pages": result["revised_pages"] if result["revised_pages"] else state["story_pages"],
            "revision_count": state["revision_count"] + 1,
            "current_step": "story_writer",
        }
