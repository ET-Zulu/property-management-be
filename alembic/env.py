from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

import sys
from pathlib import Path
import os

from dotenv import load_dotenv

# ============================================
# ALEMBIC CONFIG
# ============================================

config = context.config

# Logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ============================================
# APP PATH SETUP
# ============================================

sys.path.append(str(Path(__file__).parent.parent))

# ============================================
# LOAD ENV VARIABLES
# ============================================

load_dotenv()

database_url = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres123@localhost:5432/property_auction_db",
)

config.set_main_option("sqlalchemy.url", database_url)

# ============================================
# IMPORT BASE + MODELS
# ============================================

from app.db.base import Base

# IMPORTANT:
# Import all models so Alembic can detect them
from app.models import *

# ============================================
# TARGET METADATA
# ============================================

target_metadata = Base.metadata


# ============================================
# OFFLINE MIGRATIONS
# ============================================


def run_migrations_offline() -> None:

    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


# ============================================
# ONLINE MIGRATIONS
# ============================================


def run_migrations_online() -> None:

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


# ============================================
# RUN MIGRATIONS
# ============================================

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

