"""Copy application tables from the legacy SQLite database to PostgreSQL."""

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from sqlalchemy import JSON, MetaData, Table, func, inspect, select, text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.engine import make_url

from app.config import settings
from app.db.models import Base


def _read_sqlite_tables(connection: Any) -> dict[str, list[dict[str, Any]]]:
    inspector = inspect(connection)
    source_tables = set(inspector.get_table_names())
    copied: dict[str, list[dict[str, Any]]] = {}

    for table_name, target_table in Base.metadata.tables.items():
        if table_name not in source_tables:
            continue

        source_table = Table(table_name, MetaData(), autoload_with=connection)
        source_columns = set(source_table.c.keys())
        common_columns = [
            column.name
            for column in target_table.columns
            if column.name in source_columns
        ]
        rows = connection.execute(
            select(*(source_table.c[name] for name in common_columns))
        ).mappings()

        copied_rows = []
        for row in rows:
            values = dict(row)
            for column in target_table.columns:
                value = values.get(column.name)
                if isinstance(column.type, JSON) and isinstance(value, str):
                    values[column.name] = json.loads(value)
            copied_rows.append(values)
        copied[table_name] = copied_rows

    if not copied:
        raise ValueError("The SQLite file contains no recognized application tables.")

    return copied


async def migrate(source_path: Path, target_url: str) -> None:
    if not source_path.is_file():
        raise FileNotFoundError(f"SQLite source database does not exist: {source_path}")
    if make_url(target_url).get_backend_name() != "postgresql":
        raise ValueError("The target DATABASE_URL must use PostgreSQL.")

    source_engine = create_async_engine(
        f"sqlite+aiosqlite:///{source_path.resolve().as_posix()}",
    )
    target_engine = create_async_engine(target_url, pool_pre_ping=True)
    try:
        async with source_engine.connect() as source_connection:
            tables = await source_connection.run_sync(_read_sqlite_tables)

        async with target_engine.begin() as target_connection:
            await target_connection.run_sync(Base.metadata.create_all)

            for table_name in Base.metadata.tables:
                target_table = Base.metadata.tables[table_name]
                count = await target_connection.scalar(
                    select(func.count()).select_from(target_table)
                )
                if count:
                    raise RuntimeError(
                        f"Target table {table_name!r} is not empty; refusing to merge."
                    )

            for table_name, rows in tables.items():
                if not rows:
                    continue
                target_table = Base.metadata.tables[table_name]
                for start in range(0, len(rows), 500):
                    await target_connection.execute(
                        target_table.insert(),
                        rows[start : start + 500],
                    )

            for table_name, target_table in Base.metadata.tables.items():
                if table_name not in tables or not tables[table_name]:
                    continue
                sequence_column = target_table.autoincrement_column
                if sequence_column is None:
                    continue
                max_id = await target_connection.scalar(
                    select(func.max(sequence_column))
                )
                if max_id is not None:
                    await target_connection.execute(
                        text(
                            "SELECT setval(pg_get_serial_sequence(:table_name, "
                            ":column_name), :max_id, true)"
                        ),
                        {
                            "table_name": table_name,
                            "column_name": sequence_column.name,
                            "max_id": max_id,
                        },
                    )
    finally:
        await source_engine.dispose()
        await target_engine.dispose()

    for table_name, rows in tables.items():
        print(f"{table_name}: copied {len(rows)} rows")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Copy the application tables from SQLite to PostgreSQL."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("./applyer.db"),
        help="Path to the existing SQLite database (default: ./applyer.db)",
    )
    parser.add_argument(
        "--target",
        default=settings.database_url,
        help="PostgreSQL SQLAlchemy async URL (defaults to DATABASE_URL)",
    )
    args = parser.parse_args()
    asyncio.run(migrate(args.source, args.target))


if __name__ == "__main__":
    main()
