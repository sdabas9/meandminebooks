import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.pipeline.state import BookPipelineState
from app.pipeline.nodes.story_writer import story_writer_node


def make_base_state(**overrides) -> BookPipelineState:
    """Helper to create a default pipeline state for tests."""
    state: BookPipelineState = {
        "kid_name": "Luna",
        "kid_age": 5,
        "moral": "kindness",
        "photo_url": "https://example.com/photo.jpg",
        "story_pages": [],
        "image_prompts": [],
        "image_urls": [],
        "revision_count": 0,
        "retry_counts": {},
        "current_step": "story_writer",
        "error": None,
    }
    state.update(overrides)
    return state


@pytest.mark.asyncio
async def test_story_writer_generates_pages():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='[{"page_number": 1, "text": "Once upon a time, Luna found a lost puppy."}, {"page_number": 2, "text": "Luna decided to help the puppy find its home."}]')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    state = make_base_state()

    with patch("app.pipeline.nodes.story_writer.get_anthropic_client", return_value=mock_client):
        result = await story_writer_node(state)

    assert len(result["story_pages"]) == 2
    assert result["story_pages"][0]["page_number"] == 1
    assert "Luna" in result["story_pages"][0]["text"]
    assert result["current_step"] == "story_editor"
