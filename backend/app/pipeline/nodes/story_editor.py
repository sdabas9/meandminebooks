from app.pipeline.llm import story_completion
from app.pipeline.prompts import load_prompt
from app.pipeline.state import BookPipelineState


async def story_editor_node(state: BookPipelineState) -> dict:
    prompt = load_prompt(
        "story_editor",
        kid_name=state["kid_name"],
        kid_age=state["kid_age"],
        kid_gender=state["kid_gender"],
        theme=state["theme"],
        setting=state.get("setting") or "any",
        objects=state.get("objects") or "none specified",
        story_text=state["story_text"],
    )

    feedback, model_id = await story_completion(prompt, max_tokens=2048)

    return {
        "editor_feedback": feedback,
        "model_logs": state.get("model_logs", []) + [{
            "step": "story_editor",
            "model": model_id,
            "input": prompt,
            "output": feedback,
        }],
        "current_step": "story_rewriter",
    }
