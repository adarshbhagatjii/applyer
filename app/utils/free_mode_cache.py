"""Durable, single-flight cache for free-mode application workflows."""

import asyncio
import hashlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Any

from sqlalchemy.engine import make_url

from app.config import settings


_RUNNING_LEASE_SECONDS = 15 * 60


def _default_cache_path() -> Path:
    database_url = make_url(settings.database_url)
    database_path = database_url.database
    if database_url.get_backend_name() != "sqlite" or not database_path or database_path == ":memory:":
        database_path = settings.langgraph_checkpoint_db
    path = Path(database_path).expanduser().resolve()
    return path.with_name(f"{path.stem}.free_mode_cache.sqlite3")


def make_free_mode_cache_key(
    *,
    user_id: int,
    input_type: str,
    raw_text: str | None,
    image_bytes: bytes | None,
    profile_version: str,
    provider: str = "groq",
    model_name: str | None = None,
    temperature: float = 0.2,
) -> str:
    input_digest = hashlib.sha256(
        (raw_text or "").encode("utf-8")
        if input_type == "text"
        else (image_bytes or b"")
    ).hexdigest()
    payload = {
        "mode": "free",
        "user_id": user_id,
        "input_type": input_type,
        "input_digest": input_digest,
        "profile_version": profile_version,
        "provider": provider,
        "model_name": model_name,
        "temperature": temperature,
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


class FreeModeCache:
    """SQLite-backed request claim and per-step result cache."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else _default_cache_path()

    def _connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 30000")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS free_mode_requests (
                request_key TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                thread_id TEXT NOT NULL,
                extracted_job TEXT,
                combined_result TEXT,
                response TEXT,
                error_message TEXT,
                retry_after_at REAL,
                updated_at REAL NOT NULL
            )
            """
        )
        return connection

    @staticmethod
    def _decode_row(row: sqlite3.Row) -> dict[str, Any]:
        decoded = dict(row)
        for field in ("extracted_job", "combined_result", "response"):
            if decoded[field] is not None:
                decoded[field] = json.loads(decoded[field])
        return decoded

    async def claim(self, request_key: str, thread_id: str) -> dict[str, Any]:
        return await asyncio.to_thread(self._claim, request_key, thread_id)

    def _claim(self, request_key: str, thread_id: str) -> dict[str, Any]:
        now = time.time()
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM free_mode_requests WHERE request_key = ?",
                (request_key,),
            ).fetchone()
            if row is None:
                connection.execute(
                    """
                    INSERT INTO free_mode_requests
                        (request_key, status, thread_id, updated_at)
                    VALUES (?, 'running', ?, ?)
                    """,
                    (request_key, thread_id, now),
                )
                connection.commit()
                return {
                    "claimed": True,
                    "status": "running",
                    "thread_id": thread_id,
                    "extracted_job": None,
                    "combined_result": None,
                    "response": None,
                    "error_message": None,
                    "retry_after_at": None,
                }

            entry = self._decode_row(row)
            if entry["status"] == "complete":
                connection.commit()
                entry.update(claimed=False, cache_hit=True)
                return entry

            if entry["status"] == "running" and now - entry["updated_at"] < _RUNNING_LEASE_SECONDS:
                connection.commit()
                entry.update(claimed=False, duplicate=True)
                return entry

            if entry["retry_after_at"] and entry["retry_after_at"] > now:
                connection.commit()
                entry.update(claimed=False, rate_limited=True)
                return entry

            connection.execute(
                """
                UPDATE free_mode_requests
                SET status = 'running', thread_id = ?, error_message = NULL,
                    retry_after_at = NULL, updated_at = ?
                WHERE request_key = ?
                """,
                (thread_id, now, request_key),
            )
            connection.commit()
            entry.update(
                claimed=True,
                status="running",
                thread_id=thread_id,
                error_message=None,
                retry_after_at=None,
            )
            return entry
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    async def get_step(self, request_key: str, step: str) -> dict[str, Any] | None:
        return await asyncio.to_thread(self._get_step, request_key, step)

    def _get_step(self, request_key: str, step: str) -> dict[str, Any] | None:
        if step not in {"extracted_job", "combined_result"}:
            raise ValueError(f"Unsupported free-mode cache step: {step}")
        connection = self._connect()
        try:
            row = connection.execute(
                f"SELECT {step} FROM free_mode_requests WHERE request_key = ?",
                (request_key,),
            ).fetchone()
            return json.loads(row[step]) if row and row[step] else None
        finally:
            connection.close()

    async def save_step(
        self,
        request_key: str,
        step: str,
        value: dict[str, Any],
    ) -> None:
        await asyncio.to_thread(self._save_step, request_key, step, value)

    def _save_step(self, request_key: str, step: str, value: dict[str, Any]) -> None:
        if step not in {"extracted_job", "combined_result"}:
            raise ValueError(f"Unsupported free-mode cache step: {step}")
        connection = self._connect()
        try:
            result = connection.execute(
                f"UPDATE free_mode_requests SET {step} = ?, updated_at = ? WHERE request_key = ?",
                (json.dumps(value, sort_keys=True), time.time(), request_key),
            )
            if result.rowcount != 1:
                raise RuntimeError("Free-mode request claim was not found while saving a step")
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    async def complete(self, request_key: str, response: dict[str, Any]) -> None:
        await asyncio.to_thread(self._complete, request_key, response)

    def _complete(self, request_key: str, response: dict[str, Any]) -> None:
        connection = self._connect()
        try:
            result = connection.execute(
                """
                UPDATE free_mode_requests
                SET status = 'complete', response = ?, error_message = NULL,
                    retry_after_at = NULL, updated_at = ?
                WHERE request_key = ?
                """,
                (json.dumps(response, sort_keys=True), time.time(), request_key),
            )
            if result.rowcount != 1:
                raise RuntimeError("Free-mode request claim was not found while completing")
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    async def fail(
        self,
        request_key: str,
        error_message: str,
        retry_after_seconds: float | None = None,
    ) -> None:
        await asyncio.to_thread(
            self._fail,
            request_key,
            error_message,
            retry_after_seconds,
        )

    def _fail(
        self,
        request_key: str,
        error_message: str,
        retry_after_seconds: float | None,
    ) -> None:
        retry_after_at = (
            time.time() + retry_after_seconds if retry_after_seconds and retry_after_seconds > 0 else None
        )
        connection = self._connect()
        try:
            result = connection.execute(
                """
                UPDATE free_mode_requests
                SET status = 'failed', error_message = ?, retry_after_at = ?, updated_at = ?
                WHERE request_key = ?
                """,
                (error_message, retry_after_at, time.time(), request_key),
            )
            if result.rowcount != 1:
                raise RuntimeError("Free-mode request claim was not found while failing")
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


free_mode_cache = FreeModeCache()
