import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.pipeline.state import BookPipelineState
from app.pipeline.nodes.story_writer import story_writer_node
from app.pipeline.nodes.story_editor import story_editor_node
from app.pipeline.nodes.art_director import art_director_node
from app.pipeline.nodes.image_generator import image_generator_node
from app.pipeline.nodes.art_critic import art_critic_node
from app.pipeline.nodes.pdf_composer import pdf_composer_node


def make_base_state(**overrides) -> BookPipelineState:
    """Helper to create a default pipeline state for tests."""
    state: BookPipelineState = {
        "book_id": "test-book-id",
        "kid_name": "Luna",
        "kid_age": 5,
        "theme": "kindness",
        "photo_url": "https://example.com/photo.jpg",
        "story_pages": [],
        "image_prompts": [],
        "image_urls": [],
        "revision_count": 0,
        "retry_counts": {},
        "current_step": "story_writer",
        "error": None,
        "pdf_url": None,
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


# Story Editor tests
@pytest.mark.asyncio
async def test_story_editor_approves_good_story():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"approved": true, "feedback": "Great story!", "revised_pages": []}')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    state = make_base_state(
        story_pages=[
            {"page_number": 1, "text": "Once upon a time, Luna found a lost puppy."},
            {"page_number": 2, "text": "Luna decided to help the puppy find its home."},
        ],
        current_step="story_editor",
    )

    with patch("app.pipeline.nodes.story_editor.get_anthropic_client", return_value=mock_client):
        result = await story_editor_node(state)

    assert result["current_step"] == "art_director"


@pytest.mark.asyncio
async def test_story_editor_requests_revision():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"approved": false, "feedback": "Needs more moral emphasis", "revised_pages": [{"page_number": 1, "text": "Revised page."}]}')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    state = make_base_state(
        story_pages=[{"page_number": 1, "text": "Original page."}],
        current_step="story_editor",
        revision_count=0,
    )

    with patch("app.pipeline.nodes.story_editor.get_anthropic_client", return_value=mock_client):
        result = await story_editor_node(state)

    assert result["current_step"] == "story_writer"
    assert result["revision_count"] == 1


@pytest.mark.asyncio
async def test_story_editor_forces_approval_after_max_revisions():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"approved": false, "feedback": "Still not great", "revised_pages": []}')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    state = make_base_state(
        story_pages=[{"page_number": 1, "text": "Page text."}],
        current_step="story_editor",
        revision_count=2,
    )

    with patch("app.pipeline.nodes.story_editor.get_anthropic_client", return_value=mock_client):
        result = await story_editor_node(state)

    assert result["current_step"] == "art_director"


# Art Director test
@pytest.mark.asyncio
async def test_art_director_generates_prompts():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='["A 5-year-old girl finding a puppy in a park", "The girl walking with the puppy"]')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    state = make_base_state(
        story_pages=[
            {"page_number": 1, "text": "Luna found a puppy."},
            {"page_number": 2, "text": "Luna walked with the puppy."},
        ],
        current_step="art_director",
    )

    with patch("app.pipeline.nodes.art_director.get_anthropic_client", return_value=mock_client):
        result = await art_director_node(state)

    assert len(result["image_prompts"]) == 2
    assert result["current_step"] == "image_generator"


# Image Generator test
@pytest.mark.asyncio
async def test_image_generator_creates_images():
    mock_openai = AsyncMock()
    mock_image_response = MagicMock()
    mock_image_response.data = [MagicMock(b64_json="ZmFrZWltYWdl")]
    mock_openai.images.edit = AsyncMock(return_value=mock_image_response)

    mock_storage = AsyncMock()
    mock_storage.upload_file = AsyncMock(return_value="https://s3.example.com/images/1.png")
    mock_storage.download_file = AsyncMock(return_value=b"fake photo bytes")

    state = make_base_state(
        story_pages=[{"page_number": 1, "text": "Luna found a puppy."}],
        image_prompts=["A girl finding a puppy in a park"],
        current_step="image_generator",
    )

    with patch("app.pipeline.nodes.image_generator.get_openai_client", return_value=mock_openai), \
         patch("app.pipeline.nodes.image_generator.get_storage_service", return_value=mock_storage):
        result = await image_generator_node(state)

    assert len(result["image_urls"]) == 1
    assert result["current_step"] == "art_critic"


# Image Generator skip test (retry scenario)
@pytest.mark.asyncio
async def test_image_generator_skips_existing_images():
    mock_openai = AsyncMock()
    mock_image_response = MagicMock()
    mock_image_response.data = [MagicMock(b64_json="ZmFrZWltYWdl")]
    mock_openai.images.edit = AsyncMock(return_value=mock_image_response)

    mock_storage = AsyncMock()
    mock_storage.upload_file = AsyncMock(return_value="https://s3.example.com/images/2.png")
    mock_storage.download_file = AsyncMock(return_value=b"fake photo bytes")

    state = make_base_state(
        story_pages=[
            {"page_number": 1, "text": "Page 1."},
            {"page_number": 2, "text": "Page 2."},
        ],
        image_prompts=["prompt 1", "prompt 2"],
        image_urls=["https://s3.example.com/images/1.png", ""],  # page 1 exists, page 2 needs regen
        current_step="image_generator",
    )

    with patch("app.pipeline.nodes.image_generator.get_openai_client", return_value=mock_openai), \
         patch("app.pipeline.nodes.image_generator.get_storage_service", return_value=mock_storage):
        result = await image_generator_node(state)

    assert len(result["image_urls"]) == 2
    assert result["image_urls"][0] == "https://s3.example.com/images/1.png"  # kept
    mock_openai.images.edit.assert_called_once()  # only called for page 2


# Art Critic tests
@pytest.mark.asyncio
async def test_art_critic_approves_good_images():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"page_number": 1, "approved": true, "reason": "Good image"}')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    mock_storage = AsyncMock()
    mock_storage.download_file = AsyncMock(return_value=b"fake image bytes")

    state = make_base_state(
        story_pages=[{"page_number": 1, "text": "Luna found a puppy."}],
        image_prompts=["A girl finding a puppy"],
        image_urls=["https://s3.example.com/images/1.png"],
        current_step="art_critic",
    )

    with patch("app.pipeline.nodes.art_critic.get_anthropic_client", return_value=mock_client), \
         patch("app.pipeline.nodes.art_critic.StorageService", return_value=mock_storage):
        result = await art_critic_node(state)

    assert result["current_step"] == "pdf_composer"


@pytest.mark.asyncio
async def test_art_critic_rejects_and_loops_back():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"page_number": 1, "approved": false, "reason": "Poor quality"}')]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    mock_storage = AsyncMock()
    mock_storage.download_file = AsyncMock(return_value=b"fake image bytes")

    state = make_base_state(
        story_pages=[{"page_number": 1, "text": "Luna found a puppy."}],
        image_prompts=["A girl finding a puppy"],
        image_urls=["https://s3.example.com/images/1.png"],
        current_step="art_critic",
    )

    with patch("app.pipeline.nodes.art_critic.get_anthropic_client", return_value=mock_client), \
         patch("app.pipeline.nodes.art_critic.StorageService", return_value=mock_storage):
        result = await art_critic_node(state)

    assert result["current_step"] == "image_generator"
    assert result["image_urls"][0] == ""  # cleared for regeneration


# PDF Composer test
@pytest.mark.asyncio
async def test_pdf_composer_creates_pdf():
    mock_storage = AsyncMock()
    mock_storage.upload_file = AsyncMock(return_value="https://s3.example.com/books/book.pdf")
    mock_storage.download_file = AsyncMock(return_value=b"fake image bytes")

    state = make_base_state(
        story_pages=[
            {"page_number": 1, "text": "Luna found a puppy."},
            {"page_number": 2, "text": "Luna helped the puppy."},
        ],
        image_prompts=["prompt1", "prompt2"],
        image_urls=[
            "https://s3.example.com/images/1.png",
            "https://s3.example.com/images/2.png",
        ],
        current_step="pdf_composer",
    )

    with patch("app.pipeline.nodes.pdf_composer.get_storage_service", return_value=mock_storage), \
         patch("app.pipeline.nodes.pdf_composer.generate_pdf_bytes", return_value=b"%PDF-fake"):
        result = await pdf_composer_node(state)

    assert result["pdf_url"].endswith(".pdf")
    assert result["current_step"] == "done"
