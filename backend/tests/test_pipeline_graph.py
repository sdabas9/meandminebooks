import pytest

from app.pipeline.graph import build_book_pipeline


def test_pipeline_graph_compiles():
    graph = build_book_pipeline()
    assert graph is not None


def test_pipeline_graph_has_correct_nodes():
    graph = build_book_pipeline()
    node_names = set(graph.nodes.keys())
    expected = {"story_writer", "story_editor", "art_director", "image_generator", "art_critic", "pdf_composer"}
    assert expected.issubset(node_names)
