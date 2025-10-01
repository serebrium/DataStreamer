from __future__ import annotations

import logging
import os
from collections.abc import Mapping, Sequence
from typing import Any, Iterable, Tuple

import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, Result
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


def _resolve_db_url() -> str:
    """Resolve the database URL from the environment or Streamlit secrets.

    Returns:
        str: Fully qualified database URL.

    Raises:
        RuntimeError: If neither `.env` nor `st.secrets` define `DATABASE_URL`.
    """
    db_url = os.getenv("DATABASE_URL")
    if db_url:
        return db_url

    try:
        secrets_obj = st.secrets
    except Exception:  # pragma: no cover - secrets may be unavailable in tests
        secrets_obj = None

    if secrets_obj is not None:
        try:
            db_url = secrets_obj["DATABASE_URL"]
        except Exception:
            db_url = None

    if not db_url:
        raise RuntimeError("DATABASE_URL is not set")

    return db_url


@st.cache_resource(show_spinner=False)
def get_engine() -> Engine:
    """Return a cached SQLAlchemy engine for the configured database.

    Returns:
        Engine: SQLAlchemy engine with connection pooling enabled.
    """
    return create_engine(
        _resolve_db_url(),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        future=True,
    )


def execute_read(sql: str, params: Mapping[str, Any] | None = None) -> Result:
    """Execute a read-only query.

    Args:
        sql: SQL text with named placeholders.
        params: Parameter mapping for the query.

    Returns:
        Result: SQLAlchemy cursor result for further processing.

    Raises:
        SQLAlchemyError: Propagated when the query execution fails.
    """
    engine = get_engine()
    try:
        with engine.connect() as conn:
            return conn.execute(text(sql), params or {})
    except SQLAlchemyError as exc:  # pragma: no cover - defensive logging
        logger.exception("Database read failed: %s", exc)
        raise


def execute_write(sql: str, params: Mapping[str, Any] | None = None) -> Result:
    """Execute a write statement within a transaction.

    Args:
        sql: SQL text with named placeholders.
        params: Parameter mapping for the statement.

    Returns:
        Result: Cursor result returned by SQLAlchemy.

    Raises:
        SQLAlchemyError: Propagated when the write fails.
    """
    engine = get_engine()
    try:
        with engine.begin() as conn:
            result = conn.execute(text(sql), params or {})
        return result
    except SQLAlchemyError as exc:  # pragma: no cover - defensive logging
        logger.exception("Database write failed: %s", exc)
        raise


def _prepare_query_params(query: str, params: Any) -> Tuple[str, Mapping[str, Any]]:
    """Normalise parameters for SQLAlchemy text queries.

    Args:
        query: Raw SQL string containing positional placeholders.
        params: Parameters provided as mapping, sequence or scalar.

    Returns:
        Tuple[str, Mapping[str, Any]]: Converted SQL string and mapping ready for
        SQLAlchemy execution.
    """
    if params is None:
        return query, {}

    if isinstance(params, Mapping):
        return query, dict(params)

    if isinstance(params, Sequence) and not isinstance(params, (str, bytes, bytearray)):
        prepared: dict[str, Any] = {}
        converted_query = query
        for idx, value in enumerate(params):
            placeholder = f":param_{idx}"
            converted_query = converted_query.replace("%s", placeholder, 1)
            prepared[f"param_{idx}"] = value
        return converted_query, prepared

    # Fallback for single scalar values
    converted_query = query.replace("%s", ":param_0", 1)
    return converted_query, {"param_0": params}


class DatabaseManager:
    """Compatibility wrapper around the shared SQLAlchemy engine."""

    def __init__(self) -> None:
        self._engine = get_engine()
        try:
            self.init_database()
        except SQLAlchemyError as exc:  # pragma: no cover - initialization guard
            logger.exception("Database initialization failed: %s", exc)
            raise

    def get_connection(self):
        """Return a raw DB-API connection for legacy integrations.

        Returns:
            Any: Native DB-API connection object.
        """
        return self._engine.raw_connection()

    def init_database(self) -> None:
        """Create missing legacy tables when running outside migrations."""
        statements = [
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                priority TEXT DEFAULT 'medium',
                status TEXT DEFAULT 'new',
                deadline DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS archives (
                id SERIAL PRIMARY KEY,
                period_name TEXT NOT NULL,
                archive_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                data JSONB NOT NULL,
                tasks JSONB,
                metadata JSONB
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS change_history (
                id SERIAL PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                action TEXT NOT NULL,
                details TEXT,
                user_id TEXT
            )
            """,
        ]
        engine = get_engine()
        with engine.begin() as conn:
            for stmt in statements:
                conn.execute(text(stmt))

    def execute_query(self, query: str, params: Any = None, fetch: bool = False):
        """Execute a SQL statement with optional fetching.

        Args:
            query: SQL text with positional or named placeholders.
            params: Parameters for the statement.
            fetch: Whether to return rows for read operations.

        Returns:
            Optional[list[dict[str, Any]]]: Query rows when `fetch` is True, otherwise None.
        """
        converted_query, prepared_params = _prepare_query_params(query, params)
        if fetch:
            result = execute_read(converted_query, prepared_params)
            return [dict(row) for row in result.mappings().all()]
        execute_write(converted_query, prepared_params)
        return None

    def execute_many(self, query: str, params_list: Iterable[Any]):
        """Execute a statement for multiple parameter sets in a single transaction.

        Args:
            query: SQL text with placeholders.
            params_list: Iterable of parameter sets to execute.
        """
        params_iter = list(params_list)
        if not params_iter:
            return

        converted_query: str | None = None
        normalized_params = []
        for params in params_iter:
            converted_query, prepared = _prepare_query_params(
                converted_query or query,
                params,
            )
            normalized_params.append(prepared)

        engine = get_engine()
        with engine.begin() as conn:
            conn.execute(text(converted_query or query), normalized_params)
