from app.pipeline.json_utils import extract_json
from app.pipeline.llm import story_completion
from app.pipeline.prompts import load_prompt
from app.pipeline.state import BookPipelineState


async def art_director_node(state: BookPipelineState) -> dict:
    prompt = load_prompt(
        "art_director",
        kid_name=state["kid_name"],
        kid_age=state["kid_age"],
        kid_gender=state["kid_gender"],
        story_text=state["story_text"],
    )

    text, model_id = await story_completion(prompt, max_tokens=8192)
    pages_with_prompts = extract_json(text)

    story_pages = [
        {"page_number": p["page_number"], "text": p["text"]}
        for p in pages_with_prompts
    ]
    image_prompts = [p["image_prompt"] for p in pages_with_prompts]
    page_characters = [p.get("characters", []) for p in pages_with_prompts]

    return {
        "story_pages": story_pages,
        "image_prompts": image_prompts,
        "page_characters": page_characters,
        "model_logs": state.get("model_logs", []) + [{
            "step": "art_director",
            "model": model_id,
            "input": prompt,
            "output": text,
        }],
        "current_step": "character_sheet",
    }
