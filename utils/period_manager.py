from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from utils.db_manager import execute_read, execute_write, get_engine

logger = logging.getLogger(__name__)


def _normalize_period(row: Mapping[str, Any]) -> Dict[str, Any]:
    """Convert a SQLAlchemy row mapping to a serialisable dict.

    Args:
        row: Row mapping returned by SQLAlchemy.

    Returns:
        dict[str, Any]: JSON serialisable period payload.
    """
    period = dict(row)
    for key in ("start_date", "end_date", "closed_at"):
        value = period.get(key)
        if hasattr(value, "isoformat"):
            period[key] = value.isoformat()
    metadata = period.get("metadata")
    if isinstance(metadata, str):
        metadata_str = metadata.strip()
        if metadata_str:
            try:
                period["metadata"] = json.loads(metadata_str)
            except json.JSONDecodeError:
                period["metadata"] = metadata
        else:
            period["metadata"] = {}
    elif metadata is None:
        period["metadata"] = None
    return period


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_periods() -> List[Dict[str, Any]]:
    result = execute_read(
        """
        SELECT id, period_name, start_date, end_date, status,
               total_records, total_wet, total_dry, metadata, closed_at
        FROM periods
        ORDER BY closed_at DESC NULLS LAST
        """
    )
    return [_normalize_period(row) for row in result.mappings().all()]


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_period_data(period_id: int) -> pd.DataFrame:
    result = execute_read(
        """
        SELECT nr, sekcja, mokre_netto, suche_netto, kolor, pojemnik
        FROM archived_production
        WHERE period_id = :period_id
        ORDER BY nr
        """,
        {"period_id": period_id},
    )
    rows = [dict(row) for row in result.mappings().all()]
    if not rows:
        return pd.DataFrame(
            columns=["Nr", "Sekcja", "Mokre_netto", "Suche_netto", "Kolor", "Pojemnik"]
        )
    df = pd.DataFrame(rows)
    df = df.rename(
        columns={
            "nr": "Nr",
            "sekcja": "Sekcja",
            "mokre_netto": "Mokre_netto",
            "suche_netto": "Suche_netto",
            "kolor": "Kolor",
            "pojemnik": "Pojemnik",
        }
    )
    return df


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_period_by_id(period_id: int) -> Optional[Dict[str, Any]]:
    result = execute_read(
        """
        SELECT id, period_name, start_date, end_date, status,
               total_records, total_wet, total_dry, metadata, closed_at
        FROM periods
        WHERE id = :period_id
        """,
        {"period_id": period_id},
    )
    row = result.mappings().first()
    if not row:
        return None
    return _normalize_period(row)


def _invalidate_period_caches() -> None:
    """Clear cached datasets tied to period queries."""
    caches = [_fetch_periods, _fetch_period_data, _fetch_period_by_id]
    for cache_func in caches:
        try:
            cache_func.clear()
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Failed to clear cache %s: %s", cache_func.__name__, exc)


class PeriodManager:
    """Manage production periods using shared DB utilities."""

    def close_period(
        self,
        period_name: str,
        start_date: datetime,
        end_date: datetime,
        current_data_df: pd.DataFrame,
    ) -> int:
        """Archive the current dataset and register a closed period.

        Args:
            period_name: Human friendly label for the archive.
            start_date: Period start date.
            end_date: Period end date.
            current_data_df: Snapshot of production data to archive.

        Returns:
            int: Identifier of the newly created period.
        """
        engine = get_engine()
        try:
            with engine.begin() as conn:
                insert_period = conn.execute(
                    text(
                        """
                        INSERT INTO periods (period_name, start_date, end_date, status,
                                            total_records, total_wet, total_dry, metadata)
                        VALUES (:period_name, :start_date, :end_date, 'closed',
                                :total_records, :total_wet, :total_dry, :metadata)
                        RETURNING id
                        """
                    ),
                    {
                        "period_name": period_name,
                        "start_date": start_date,
                        "end_date": end_date,
                        "total_records": int(len(current_data_df)),
                        "total_wet": (
                            float(current_data_df["Mokre_netto"].sum())
                            if not current_data_df.empty
                            else 0.0
                        ),
                        "total_dry": (
                            float(current_data_df["Suche_netto"].sum())
                            if not current_data_df.empty
                            else 0.0
                        ),
                        "metadata": json.dumps(
                            {
                                "sections": (
                                    int(current_data_df["Sekcja"].nunique())
                                    if not current_data_df.empty
                                    else 0
                                ),
                                "colors": (
                                    int(current_data_df["Kolor"].nunique())
                                    if not current_data_df.empty
                                    else 0
                                ),
                                "containers": (
                                    int(current_data_df["Pojemnik"].nunique())
                                    if not current_data_df.empty
                                    else 0
                                ),
                            }
                        ),
                    },
                )
                period_id = insert_period.scalar_one()

                if not current_data_df.empty:
                    insert_rows = [
                        {
                            "period_id": period_id,
                            "nr": int(row.get("Nr", 0)),
                            "sekcja": str(row.get("Sekcja", "")),
                            "mokre_netto": float(row.get("Mokre_netto", 0.0)),
                            "suche_netto": float(row.get("Suche_netto", 0.0)),
                            "kolor": str(row.get("Kolor", "")),
                            "pojemnik": str(row.get("Pojemnik", "")),
                        }
                        for row in current_data_df.to_dict(orient="records")
                    ]
                    conn.execute(
                        text(
                            """
                            INSERT INTO archived_production
                                (period_id, nr, sekcja, mokre_netto, suche_netto, kolor, pojemnik)
                            VALUES
                                (:period_id, :nr, :sekcja, :mokre_netto, :suche_netto, :kolor, :pojemnik)
                            """
                        ),
                        insert_rows,
                    )
        except SQLAlchemyError as exc:
            logger.exception("Error closing period: %s", exc)
            raise Exception(f"Error closing period: {exc}") from exc

        _invalidate_period_caches()
        return period_id

    def get_all_periods(self) -> List[Dict[str, Any]]:
        """Return metadata about all archived periods.

        Returns:
            list[dict[str, Any]]: Metadata for each stored period.
        """
        return _fetch_periods()

    def get_period_data(self, period_id: int) -> pd.DataFrame:
        """Return archived production data for the given period.

        Args:
            period_id: Identifier of the archived period.

        Returns:
            pandas.DataFrame: Production rows mapped to the period.
        """
        return _fetch_period_data(period_id)

    def get_period_by_id(self, period_id: int) -> Optional[Dict[str, Any]]:
        """Return period metadata by identifier.

        Args:
            period_id: Identifier of the archived period.

        Returns:
            Optional[dict[str, Any]]: Period metadata if found.
        """
        return _fetch_period_by_id(period_id)

    def delete_period(self, period_id: int) -> bool:
        """Delete a period and associated records.

        Args:
            period_id: Identifier of the period to remove.

        Returns:
            bool: True when the deletion completes.
        """
        try:
            execute_write(
                "DELETE FROM periods WHERE id = :period_id", {"period_id": period_id}
            )
        except SQLAlchemyError as exc:
            logger.exception("Error deleting period: %s", exc)
            raise Exception(f"Error deleting period: {exc}") from exc
        _invalidate_period_caches()
        return True

    def compare_periods(self, period_id_1: int, period_id_2: int) -> Dict[str, Any]:
        """Compare aggregate statistics of two periods.

        Args:
            period_id_1: Identifier of the baseline period.
            period_id_2: Identifier of the comparison period.

        Returns:
            dict[str, Any]: Normalised comparison payload.

        Raises:
            Exception: If one or both periods are missing.
        """
        period1 = self.get_period_by_id(period_id_1)
        period2 = self.get_period_by_id(period_id_2)

        if not period1 or not period2:
            raise Exception("One or both periods not found")

        def _safe_ratio(diff: float, base: float) -> float:
            return (diff / base * 100) if base else 0.0

        differences = {
            "records_diff": period2["total_records"] - period1["total_records"],
            "wet_diff": period2["total_wet"] - period1["total_wet"],
            "dry_diff": period2["total_dry"] - period1["total_dry"],
            "records_pct": _safe_ratio(
                period2["total_records"] - period1["total_records"],
                period1["total_records"],
            ),
            "wet_pct": _safe_ratio(
                period2["total_wet"] - period1["total_wet"], period1["total_wet"]
            ),
            "dry_pct": _safe_ratio(
                period2["total_dry"] - period1["total_dry"], period1["total_dry"]
            ),
        }

        return {
            "period1": period1,
            "period2": period2,
            "differences": differences,
        }
