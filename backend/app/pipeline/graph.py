import logging

from app.pipeline.checkpoint import save_checkpoint
from app.pipeline.state import BookPipelineState
from app.pipeline.nodes.story_writer import story_writer_node
from app.pipeline.nodes.story_editor import story_editor_node
from app.pipeline.nodes.story_rewriter import story_rewriter_node
from app.pipeline.nodes.art_director import art_director_node
from app.pipeline.nodes.character_sheet import character_sheet_node
from app.pipeline.nodes.image_generator import image_generator_node
from app.pipeline.nodes.image_illustrator import image_illustrator_node
from app.pipeline.nodes.pdf_composer import pdf_composer_node

logger = logging.getLogger(__name__)

STEP_ORDER = [
    "story_writer", "story_editor", "story_rewriter",
    "art_director", "character_sheet", "image_generator", "image_illustrator", "pdf_composer", "done",
]

PIPELINE_STEPS = [
    ("story_writer", story_writer_node),
    ("story_editor", story_editor_node),
    ("story_rewriter", story_rewriter_node),
    ("art_director", art_director_node),
    ("character_sheet", character_sheet_node),
    ("image_generator", image_generator_node),
    ("image_illustrator", image_illustrator_node),
    ("pdf_composer", pdf_composer_node),
]


def _step_index(step: str) -> int:
    try:
        return STEP_ORDER.index(step)
    except ValueError:
        return 0


async def run_pipeline(state: BookPipelineState) -> BookPipelineState:
    """Run the book generation pipeline as a simple sequential loop with checkpointing."""
    current = state.get("current_step", "story_writer")

    for step_name, node_fn in PIPELINE_STEPS:
        # Skip steps we've already completed (resume support)
        if _step_index(current) > _step_index(step_name):
            logger.info("Skipping %s (already past)", step_name)
            continue

        logger.info("Running %s", step_name)
        result = await node_fn(state)
        state = {**state, **result}

        if "book_id" in state:
            await save_checkpoint(state["book_id"], state)

    return state
