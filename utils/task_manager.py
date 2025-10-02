from __future__ import annotations

import datetime
import logging
import uuid
from collections.abc import Mapping
from typing import Any, Dict, List, Optional

import streamlit as st

from utils.db_manager import execute_read, execute_write

logger = logging.getLogger(__name__)


def _normalize_task(row: Mapping[str, Any]) -> Dict[str, Any]:
    """Convert SQLAlchemy row mapping to a serialisable dict."""
    task = dict(row)
    for key in ("deadline", "created_at", "updated_at"):
        value = task.get(key)
        if hasattr(value, "isoformat"):
            task[key] = value.isoformat()
    return task


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_all_tasks() -> List[Dict[str, Any]]:
    result = execute_read(
        """
        SELECT id, title, description, priority, status, deadline, created_at, updated_at
        FROM tasks
        ORDER BY created_at DESC
        """
    )
    return [_normalize_task(row) for row in result.mappings().all()]


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_task_by_id(task_id: str) -> Optional[Dict[str, Any]]:
    result = execute_read(
        """
        SELECT id, title, description, priority, status, deadline, created_at, updated_at
        FROM tasks
        WHERE id = :task_id
        """,
        {"task_id": task_id},
    )
    row = result.mappings().first()
    if not row:
        return None
    return _normalize_task(row)


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_tasks_by_status(status: str) -> List[Dict[str, Any]]:
    result = execute_read(
        """
        SELECT id, title, description, priority, status, deadline, created_at, updated_at
        FROM tasks
        WHERE status = :status
        ORDER BY created_at DESC
        """,
        {"status": status},
    )
    return [_normalize_task(row) for row in result.mappings().all()]


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_overdue_tasks() -> List[Dict[str, Any]]:
    result = execute_read(
        """
        SELECT id, title, description, priority, status, deadline, created_at, updated_at
        FROM tasks
        WHERE status != 'completed' AND deadline < CURRENT_DATE
        ORDER BY deadline ASC
        """
    )
    return [_normalize_task(row) for row in result.mappings().all()]


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_upcoming_tasks(days: int) -> List[Dict[str, Any]]:
    result = execute_read(
        """
        SELECT id, title, description, priority, status, deadline, created_at, updated_at
        FROM tasks
        WHERE status != 'completed'
          AND deadline >= CURRENT_DATE
          AND deadline <= CURRENT_DATE + (:days * INTERVAL '1 day')
        ORDER BY deadline ASC
        """,
        {"days": days},
    )
    return [_normalize_task(row) for row in result.mappings().all()]


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_task_stats() -> Dict[str, int]:
    result = execute_read(
        """
        SELECT
            COUNT(*) as total,
            COUNT(*) FILTER (WHERE status = 'new') as new,
            COUNT(*) FILTER (WHERE status = 'in_progress') as in_progress,
            COUNT(*) FILTER (WHERE status = 'completed') as completed,
            COUNT(*) FILTER (WHERE status != 'completed' AND deadline < CURRENT_DATE) as overdue
        FROM tasks
        """
    )
    row = result.mappings().first()
    if not row:
        return {"total": 0, "new": 0, "in_progress": 0, "completed": 0, "overdue": 0}
    return dict(row)


def _invalidate_task_caches() -> None:
    """Clear cached task data after any write operation."""
    caches = [
        _fetch_all_tasks,
        _fetch_task_by_id,
        _fetch_tasks_by_status,
        _fetch_overdue_tasks,
        _fetch_upcoming_tasks,
        _fetch_task_stats,
    ]
    for cache_func in caches:
        try:
            cache_func.clear()
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Failed to clear cache %s: %s", cache_func.__name__, exc)


class TaskManager:
    """Manage CRUD operations for tasks table."""

    def add_task(
        self,
        title: str,
        description: str = "",
        priority: str = "medium",
        deadline: Optional[str] = None,
    ) -> str:
        """Create and persist a new task.

        Args:
            title: Task title displayed to the user.
            description: Optional extended task description.
            priority: Importance flag (`low`, `medium`, `high`).
            deadline: ISO formatted deadline date string.

        Returns:
            str: Identifier of the created task.
        """
        task_id = str(uuid.uuid4())
        now = datetime.datetime.now()
        deadline_value = deadline or datetime.date.today().isoformat()
        execute_write(
            """
            INSERT INTO tasks (id, title, description, priority, status, deadline, created_at, updated_at)
            VALUES (:id, :title, :description, :priority, :status, :deadline, :created_at, :updated_at)
            """,
            {
                "id": task_id,
                "title": title,
                "description": description,
                "priority": priority,
                "status": "new",
                "deadline": deadline_value,
                "created_at": now,
                "updated_at": now,
            },
        )
        _invalidate_task_caches()
        return task_id

    def get_tasks(self) -> List[Dict[str, Any]]:
        """Return all tasks ordered by creation date.

        Returns:
            list[dict[str, Any]]: Tasks sorted with newest first.
        """
        return _fetch_all_tasks()

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Return a single task by its identifier.

        Args:
            task_id: UUID of the task.

        Returns:
            Optional[dict[str, Any]]: Task payload if found.
        """
        return _fetch_task_by_id(task_id)

    def update_task_status(self, task_id: str, new_status: str) -> bool:
        """Update only the status column.

        Args:
            task_id: Identifier of the task to update.
            new_status: New workflow status.

        Returns:
            bool: True when the update succeeds.
        """
        execute_write(
            """
            UPDATE tasks
            SET status = :status, updated_at = :updated_at
            WHERE id = :task_id
            """,
            {
                "status": new_status,
                "updated_at": datetime.datetime.now(),
                "task_id": task_id,
            },
        )
        _invalidate_task_caches()
        return True

    def update_task(self, task_id: str, **kwargs: Any) -> bool:
        """Update mutable task fields provided via kwargs.

        Args:
            task_id: Identifier of the task to modify.
            **kwargs: Column/value pairs to store.

        Returns:
            bool: True when at least one field is updated.
        """
        if not kwargs:
            return False

        allowed_updates = {
            k: v for k, v in kwargs.items() if k not in {"id", "created_at"}
        }
        if not allowed_updates:
            return False

        set_clauses = []
        params: Dict[str, Any] = {"task_id": task_id}
        for idx, (field, value) in enumerate(allowed_updates.items()):
            placeholder = f"value_{idx}"
            set_clauses.append(f"{field} = :{placeholder}")
            params[placeholder] = value

        params["updated_at"] = datetime.datetime.now()
        set_clauses.append("updated_at = :updated_at")

        execute_write(
            f"UPDATE tasks SET {', '.join(set_clauses)} WHERE id = :task_id",
            params,
        )
        _invalidate_task_caches()
        return True

    def delete_task(self, task_id: str) -> bool:
        """Delete a task by ID.

        Args:
            task_id: Identifier of the task to delete.

        Returns:
            bool: True after successful deletion.
        """
        execute_write(
            "DELETE FROM tasks WHERE id = :task_id",
            {"task_id": task_id},
        )
        _invalidate_task_caches()
        return True

    def get_tasks_by_status(self, status: str) -> List[Dict[str, Any]]:
        """Fetch tasks filtered by status.

        Args:
            status: Workflow status to filter by.

        Returns:
            list[dict[str, Any]]: Tasks matching the requested status.
        """
        return _fetch_tasks_by_status(status)

    def get_overdue_tasks(self) -> List[Dict[str, Any]]:
        """Return overdue tasks (deadline < today).

        Returns:
            list[dict[str, Any]]: Tasks that missed their deadline.
        """
        return _fetch_overdue_tasks()

    def get_upcoming_tasks(self, days: int = 7) -> List[Dict[str, Any]]:
        """Return tasks due within the provided day window.

        Args:
            days: Inclusive number of days from today.

        Returns:
            list[dict[str, Any]]: Tasks scheduled inside the window.
        """
        return _fetch_upcoming_tasks(days)

    def get_task_stats(self) -> Dict[str, int]:
        """Return counts of tasks grouped by status buckets.

        Returns:
            dict[str, int]: Aggregated counters for each status.
        """
        return _fetch_task_stats()

    def clear_tasks(self) -> None:
        """Remove all tasks from the table."""
        execute_write("DELETE FROM tasks")
        _invalidate_task_caches()
