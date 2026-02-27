from typing import TypedDict


class StoryPage(TypedDict):
    page_number: int
    text: str


class ModelLog(TypedDict):
    step: str
    model: str
    input: str
    output: str


class BookPipelineState(TypedDict):
    book_id: str
    kid_name: str
    kid_age: int
    kid_gender: str
    theme: str
    setting: str
    objects: str
    photo_url: str
    story_text: str
    story_pages: list[StoryPage]
    editor_feedback: str | None
    character_description: str | None
    page_characters: list[list[str]]
    character_reference_images: dict[str, str]
    image_prompts: list[str]
    raw_image_urls: list[str]
    image_urls: list[str]
    model_logs: list[ModelLog]
    revision_count: int
    retry_counts: dict[int, int]  # page_number -> retry count
    current_step: str
    error: str | None
    pdf_url: str | None
