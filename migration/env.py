import asyncio
from logging.config import fileConfig
from typing import List, Literal, MutableMapping, Tuple

from alembic import context, operations
from alembic.operations.ops import MigrationContext, MigrationScript
from fastocr_server.core.db import DATABASE_SCHEMA, DATABASE_URL, Base
from fastocr_server.models import *  # noqa
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

config = context.config
print(DATABASE_URL)
config.set_main_option("sqlalchemy.url", DATABASE_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def process_revision_directives(context: MigrationContext, revision: Tuple[str], directives: List[MigrationScript]):
    """Modify the MigrationScript directives to create schemata as required."""
    print("create schema ", target_metadata.tables.values())
    script = directives[0]
    for schema in frozenset(i.schema for i in target_metadata.tables.values()):
        script.upgrade_ops.ops.insert(0, operations.ops.ExecuteSQLOp(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
        script.downgrade_ops.ops.append(operations.ops.ExecuteSQLOp(f"DROP SCHEMA IF EXISTS {schema} RESTRICT"))


def include_name(
    name: str | None,
    type_: Literal[
        "schema",
        "table",
        "column",
        "index",
        "unique_constraint",
        "foreign_key_constraint",
    ],
    parent_names: MutableMapping[
        Literal[
            "schema_name",
            "table_name",
            "schema_qualified_table_name",
        ],
        str | None,
    ],
) -> bool:
    if type_ == "schema":
        return name == DATABASE_SCHEMA
    else:
        return True


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        process_revision_directives=process_revision_directives,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """
    If PG have schema with same name as role, then it will be default schema.
    In another case used public, e.t.c...

    Alembic autogeneration replacing default scheme by None and don't see objects in PG.
    Alembic will generate DDL with create commands.

    For solution, I use `connection.dialect.default_schema_name = None`
    to keep schema in include_schemas.

    Or you can use Alembic for db creation instead of `dataBase.create_tables()` by app setup.

    :param connection:
    :return:
    """
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        version_table_schema=DATABASE_SCHEMA,
        include_schemas=True,
        compare_server_default=True,
        include_name=include_name,
        process_revision_directives=process_revision_directives,
    )

    with context.begin_transaction():
        connection.dialect.default_schema_name = None
        context.run_migrations()


async def run_async_migrations() -> None:
    """In this scenario we need to create an Engine
    and associate a connection with the context.

    """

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
