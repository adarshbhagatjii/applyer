from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, JSON, MetaData, String, Table
from sqlalchemy import create_engine

from app.db.migrate_sqlite_to_postgres import _read_sqlite_tables


def test_sqlite_reader_preserves_json_and_accepts_legacy_columns(tmp_path):
    database_path = tmp_path / "legacy.sqlite"
    source_metadata = MetaData()
    user_profiles = Table(
        "user_profiles",
        source_metadata,
        Column("id", Integer, primary_key=True),
        Column("full_name", String(255), nullable=False),
        Column("email", String(255), nullable=False),
        Column("profile_data", JSON, nullable=False),
        Column("created_at", DateTime, nullable=False),
        Column("updated_at", DateTime, nullable=False),
        Column("is_active", Boolean, nullable=False),
    )
    engine = create_engine(f"sqlite:///{database_path}")
    source_metadata.create_all(engine)

    timestamp = datetime(2026, 1, 1)
    with engine.begin() as connection:
        connection.execute(
            user_profiles.insert(),
            {
                "id": 3,
                "full_name": "Test User",
                "email": "test@example.com",
                "profile_data": {"skills": ["Python"]},
                "created_at": timestamp,
                "updated_at": timestamp,
                "is_active": True,
            },
        )

    with engine.connect() as connection:
        copied = _read_sqlite_tables(connection)
    engine.dispose()

    row = copied["user_profiles"][0]
    assert row["profile_data"] == {"skills": ["Python"]}
    assert row["id"] == 3
    assert "user_id" not in row
