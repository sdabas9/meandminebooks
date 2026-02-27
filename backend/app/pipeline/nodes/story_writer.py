from app.config import Settings
from app.pipeline.llm import story_completion
from app.pipeline.prompts import load_prompt
from app.pipeline.state import BookPipelineState


async def story_writer_node(state: BookPipelineState) -> dict:
    style = Settings().story_writer_style
    prompt_name = f"story_writer_{style}" if style != "custom" else "story_writer"

    prompt = load_prompt(
        prompt_name,
        kid_name=state["kid_name"],
        kid_age=state["kid_age"],
        kid_gender=state["kid_gender"],
        theme=state["theme"],
        setting=state.get("setting") or "any",
        objects=state.get("objects") or "none specified",
    )

    story_text, model_id = await story_completion(prompt, max_tokens=4096)

    return {
        "story_text": story_text.strip(),
        "model_logs": state.get("model_logs", []) + [{
            "step": "story_writer",
            "model": model_id,
            "input": prompt,
            "output": story_text.strip(),
        }],
        "current_step": "story_editor",
    }
