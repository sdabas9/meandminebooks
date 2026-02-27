from app.pipeline.llm import story_completion
from app.pipeline.prompts import load_prompt
from app.pipeline.state import BookPipelineState


async def story_rewriter_node(state: BookPipelineState) -> dict:
    prompt = load_prompt(
        "story_rewriter",
        kid_name=state["kid_name"],
        kid_age=state["kid_age"],
        kid_gender=state["kid_gender"],
        theme=state["theme"],
        setting=state.get("setting") or "any",
        objects=state.get("objects") or "none specified",
        story_text=state["story_text"],
        editor_feedback=state["editor_feedback"],
    )

    revised, model_id = await story_completion(prompt, max_tokens=4096)

    return {
        "story_text": revised.strip(),
        "model_logs": state.get("model_logs", []) + [{
            "step": "story_rewriter",
            "model": model_id,
            "input": prompt,
            "output": revised.strip(),
        }],
        "current_step": "art_director",
    }
