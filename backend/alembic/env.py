"""Alembic environment configured to reuse the FastAPI SQLAlchemy setup."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from backend.app.config import settings
from backend.app.db.base import Base

# Import all ORM model modules so all tables are registered on Base.metadata.
from backend.app.models import candidate as _candidate_models  # noqa: F401
from backend.app.models import job as _job_models  # noqa: F401
from backend.app.models import match_result as _match_models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode using the configured database URL."""
    # Pass settings.database_url directly to bypass ConfigParser '%' interpolation
    # (e.g., URL-encoded characters like %40 in passwords).
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode against the configured database."""
    # Use create_engine directly with settings.database_url to bypass ConfigParser
    # '%' interpolation issues with URL-encoded credentials.
    connectable = create_engine(
        settings.database_url,
        poolclass=pool.NullPool,
        future=True,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
