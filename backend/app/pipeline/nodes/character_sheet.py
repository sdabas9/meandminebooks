from app.pipeline.llm import story_completion
from app.pipeline.prompts import load_prompt
from app.pipeline.state import BookPipelineState


async def character_sheet_node(state: BookPipelineState) -> dict:
    prompt = load_prompt(
        "character_sheet",
        kid_name=state["kid_name"],
        kid_age=state["kid_age"],
        kid_gender=state["kid_gender"],
        story_text=state["story_text"],
    )

    description, model_id = await story_completion(prompt, max_tokens=2048)

    return {
        "character_description": description,
        "model_logs": state.get("model_logs", []) + [{
            "step": "character_sheet",
            "model": model_id,
            "input": prompt,
            "output": description,
        }],
        "current_step": "image_generator",
    }
