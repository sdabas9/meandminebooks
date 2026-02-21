from typing import Literal

from langgraph.graph import StateGraph, START, END

from app.pipeline.state import BookPipelineState
from app.pipeline.nodes.story_writer import story_writer_node
from app.pipeline.nodes.story_editor import story_editor_node
from app.pipeline.nodes.art_director import art_director_node
from app.pipeline.nodes.image_generator import image_generator_node
from app.pipeline.nodes.art_critic import art_critic_node
from app.pipeline.nodes.pdf_composer import pdf_composer_node


def route_after_editor(state: BookPipelineState) -> Literal["story_writer", "art_director"]:
    if state["current_step"] == "story_writer":
        return "story_writer"
    return "art_director"


def route_after_critic(state: BookPipelineState) -> Literal["image_generator", "pdf_composer"]:
    if state["current_step"] == "image_generator":
        return "image_generator"
    return "pdf_composer"


def build_book_pipeline():
    builder = StateGraph(BookPipelineState)

    builder.add_node("story_writer", story_writer_node)
    builder.add_node("story_editor", story_editor_node)
    builder.add_node("art_director", art_director_node)
    builder.add_node("image_generator", image_generator_node)
    builder.add_node("art_critic", art_critic_node)
    builder.add_node("pdf_composer", pdf_composer_node)

    builder.add_edge(START, "story_writer")
    builder.add_edge("story_writer", "story_editor")
    builder.add_conditional_edges("story_editor", route_after_editor)
    builder.add_edge("art_director", "image_generator")
    builder.add_edge("image_generator", "art_critic")
    builder.add_conditional_edges("art_critic", route_after_critic)
    builder.add_edge("pdf_composer", END)

    return builder.compile()
