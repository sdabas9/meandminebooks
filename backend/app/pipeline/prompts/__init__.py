import re
from pathlib import Path

_PROMPTS_DIR = Path(__file__).parent


def load_prompt(name: str, **kwargs) -> str:
    """Load a prompt template from a .md file and substitute {key} placeholders.

    Uses manual replacement instead of str.format() to avoid conflicts
    with JSON curly braces in the prompt templates.
    """
    template = (_PROMPTS_DIR / f"{name}.md").read_text()
    for key, value in kwargs.items():
        template = template.replace("{" + key + "}", str(value))
    return template
