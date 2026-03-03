"""Database-backed config persistence.

On startup, load admin-configurable settings from the DB into os.environ
so that Settings() picks them up. On save, write to DB + os.environ.
"""

import json
import logging
import os
from datetime import datetime, timezone

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

logger = logging.getLogger(__name__)

# Admin-configurable keys (uppercase env var names)
ADMIN_CONFIG_KEYS = {
    "STORY_MODEL_PROVIDER",
    "OPENAI_STORY_MODEL",
    "ANTHROPIC_STORY_MODEL",
    "IMAGE_MODEL_PROVIDER",
    "GOOGLE_IMAGE_MODEL",
    "GOOGLE_NANO_BANANA_IMAGE_MODEL",
    "OPENAI_IMAGE_MODEL",
    "GENERATOR_STYLE_REFERENCE_URL",
    "STYLE_REFERENCE_URL",
    "STORY_WRITER_STYLE",
    "TEST_IMAGE_LIMIT",
    "DEBUG_PDF",
    "GOOGLE_MAX_RETRIES",
}


def _get_database_url() -> str:
    """Get database URL from environment (set by ECS task definition or .env)."""
    from app.config import Settings
    return Settings().database_url


async def load_config_into_env() -> None:
    """Read app_config from DB and set os.environ for each key."""
    try:
        engine = create_async_engine(_get_database_url(), pool_size=1)
        async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

        async with async_session() as session:
            result = await session.execute(
                text("SELECT data FROM app_config WHERE id = 1")
            )
            row = result.first()

        await engine.dispose()

        if not row or not row[0]:
            logger.info("No persisted config found in DB")
            return

        data: dict = row[0]
        count = 0
        for key, value in data.items():
            key_upper = key.upper()
            if key_upper in ADMIN_CONFIG_KEYS:
                os.environ[key_upper] = str(value)
                count += 1

        logger.info("Loaded %d config values from DB", count)

    except Exception:
        logger.warning("Failed to load config from DB, using defaults", exc_info=True)


async def save_config(updates: dict[str, str]) -> None:
    """Save config updates to DB and os.environ.

    updates: dict mapping UPPERCASE env var names to string values.
    """
    engine = create_async_engine(_get_database_url(), pool_size=1)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # Read current data
        result = await session.execute(
            text("SELECT data FROM app_config WHERE id = 1")
        )
        row = result.first()
        current_data: dict = row[0] if row and row[0] else {}

        # Merge updates
        current_data.update(updates)
        now = datetime.now(timezone.utc).isoformat()

        data_json = json.dumps(current_data)

        if row:
            await session.execute(
                text("UPDATE app_config SET data = cast(:data as jsonb), updated_at = :now WHERE id = 1"),
                {"data": data_json, "now": now},
            )
        else:
            await session.execute(
                text("INSERT INTO app_config (id, data, updated_at) VALUES (1, cast(:data as jsonb), :now)"),
                {"data": data_json, "now": now},
            )

        await session.commit()

    await engine.dispose()

    # Also update os.environ so Settings() picks up changes immediately
    for key, value in updates.items():
        os.environ[key.upper()] = str(value)

    logger.info("Saved %d config values to DB", len(updates))
