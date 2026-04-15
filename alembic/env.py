"""Alembic environment configuration for async migrations."""

# Ruff: this file intentionally mutates `sys.path` before importing `app.*`.
# Without this, running Alembic from a non-repo cwd can fail with
# `ModuleNotFoundError: No module named 'app'`.
# See: https://docs.astral.sh/ruff/rules/module-import-not-at-top-of-file/
# ruff: noqa: E402

import asyncio
import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Ensure repository root is on sys.path so `import app` works even when
# Alembic is executed from a different working directory (common in CI/IDEs).
_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from app.config import settings
from app.infra.db.base import Base

# Import all models so Alembic can detect them via Base.metadata
from app.infra.db.models.channel import Channel as Channel  # noqa: F401
from app.infra.db.models.deltam_meta import DeltamMeta as DeltamMeta  # noqa: F401
from app.infra.db.models.feedback_option import FeedbackOption as FeedbackOption  # noqa: F401
from app.infra.db.models.genesys_meta import GenesysMeta as GenesysMeta  # noqa: F401
from app.infra.db.models.interaction import Interaction as Interaction  # noqa: F401
from app.infra.db.models.llm_meta import LlmMeta as LlmMeta  # noqa: F401
from app.infra.db.models.message import Message as Message  # noqa: F401
from app.infra.db.models.project import Project as Project  # noqa: F401
from app.infra.db.models.quality_control import InteractionQualityControl as InteractionQualityControl  # noqa: F401
from app.infra.db.models.rasa_meta import RasaMeta as RasaMeta  # noqa: F401

# Alembic Config object
config = context.config

# Set database URL from application settings
config.set_main_option("sqlalchemy.url", settings.database_url)

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Target metadata for autogenerate support
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL and not an Engine,
    though an Engine is acceptable here as well. By skipping the Engine
    creation we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Run migrations with the given connection."""
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode with async engine."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
