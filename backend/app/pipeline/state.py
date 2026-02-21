from typing import TypedDict


class StoryPage(TypedDict):
    page_number: int
    text: str


class BookPipelineState(TypedDict):
    kid_name: str
    kid_age: int
    moral: str
    photo_url: str
    story_pages: list[StoryPage]
    image_prompts: list[str]
    image_urls: list[str]
    revision_count: int
    retry_counts: dict[int, int]  # page_number -> retry count
    current_step: str
    error: str | None
    pdf_url: str | None
