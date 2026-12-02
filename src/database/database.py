"""SQLite database management for inspection history and experiment tracking."""

from __future__ import annotations

import csv
import io
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from src.utils.config import DATABASE_PATH


class InspectionDatabase:
    """Thread-safe SQLite wrapper using parameterized queries."""

    ALLOWED_SORT_COLUMNS = {
        "timestamp",
        "anomaly_score",
        "processing_time_ms",
        "category",
        "model_used",
        "predicted_status",
    }

    def __init__(self, db_path: Path | str = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_db(self) -> None:
        """Initialize inspections and experiments tables if they do not exist."""
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS inspections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    inspection_id TEXT NOT NULL UNIQUE,
                    timestamp TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    category TEXT NOT NULL,
                    model_used TEXT NOT NULL,
                    predicted_status TEXT NOT NULL,
                    anomaly_score REAL NOT NULL,
                    threshold REAL NOT NULL,
                    processing_time_ms REAL NOT NULL,
                    suspicious_regions_count INTEGER NOT NULL DEFAULT 0,
                    explanation TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS experiments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    experiment_id TEXT NOT NULL UNIQUE,
                    timestamp TEXT NOT NULL,
                    model_architecture TEXT NOT NULL,
                    category TEXT NOT NULL,
                    image_size INTEGER NOT NULL,
                    epochs INTEGER,
                    optimizer TEXT,
                    learning_rate REAL,
                    loss_function TEXT,
                    seed INTEGER NOT NULL,
                    roc_auc REAL,
                    precision REAL,
                    recall REAL,
                    f1_score REAL,
                    pixel_auroc REAL,
                    checkpoint_path TEXT
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_inspections_timestamp ON inspections(timestamp DESC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_inspections_category ON inspections(category)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_inspections_status ON inspections(predicted_status)")

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        # Strip directory components to avoid storing local user filesystem paths.
        clean = Path(filename).name.strip()
        return clean if clean else "uploaded_image.png"

    def insert_inspection(
        self,
        filename: str,
        category: str,
        model_used: str,
        predicted_status: str,
        anomaly_score: float,
        threshold: float,
        processing_time_ms: float,
        suspicious_regions_count: int = 0,
        explanation: str = "",
        inspection_id: Optional[str] = None,
        timestamp: Optional[str] = None,
    ) -> str:
        """Persist a genuine inspection record and return its unique inspection_id."""
        now = timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        insp_id = inspection_id or f"INSP-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        safe_name = self._sanitize_filename(filename)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO inspections (
                    inspection_id, timestamp, filename, category, model_used,
                    predicted_status, anomaly_score, threshold, processing_time_ms,
                    suspicious_regions_count, explanation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    insp_id,
                    now,
                    safe_name,
                    category,
                    model_used,
                    predicted_status,
                    float(anomaly_score),
                    float(threshold),
                    float(processing_time_ms),
                    int(suspicious_regions_count),
                    explanation,
                ),
            )
        return insp_id

    def get_inspections(
        self,
        search: Optional[str] = None,
        category: Optional[str] = None,
        model_used: Optional[str] = None,
        status: Optional[str] = None,
        sort_by: str = "timestamp",
        descending: bool = True,
        limit: int = 500,
    ) -> List[Dict[str, Any]]:
        """Query inspection history with safe filtering and sorting."""
        clauses: List[str] = []
        params: List[Any] = []

        if search:
            like_term = f"%{search.strip()}%"
            clauses.append("(inspection_id LIKE ? OR filename LIKE ? OR category LIKE ?)")
            params.extend([like_term, like_term, like_term])
        if category and category != "All":
            clauses.append("category = ?")
            params.append(category)
        if model_used and model_used != "All":
            clauses.append("model_used = ?")
            params.append(model_used)
        if status and status != "All":
            clauses.append("predicted_status = ?")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sort_col = sort_by if sort_by in self.ALLOWED_SORT_COLUMNS else "timestamp"
        order_dir = "DESC" if descending else "ASC"

        query = f"""
            SELECT inspection_id, timestamp, filename, category, model_used,
                   predicted_status, anomaly_score, threshold, processing_time_ms,
                   suspicious_regions_count, explanation
            FROM inspections
            {where_sql}
            ORDER BY {sort_col} {order_dir}, id {order_dir}
            LIMIT ?
        """
        params.append(int(limit))
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_inspection_by_id(self, inspection_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT inspection_id, timestamp, filename, category, model_used,
                       predicted_status, anomaly_score, threshold, processing_time_ms,
                       suspicious_regions_count, explanation
                FROM inspections
                WHERE inspection_id = ?
                """,
                (inspection_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_dashboard_stats(self) -> Dict[str, Any]:
        """Compute real dashboard metrics directly from stored SQLite records."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_inspections,
                    SUM(CASE WHEN predicted_status = 'NORMAL' THEN 1 ELSE 0 END) AS normal_count,
                    SUM(CASE WHEN predicted_status = 'POTENTIAL DEFECT' THEN 1 ELSE 0 END) AS defect_count,
                    AVG(processing_time_ms) AS avg_processing_ms
                FROM inspections
                """
            ).fetchone()

        total = int(row["total_inspections"] or 0)
        normal = int(row["normal_count"] or 0)
        defect = int(row["defect_count"] or 0)
        defect_rate = (100.0 * defect / total) if total > 0 else 0.0
        avg_ms = float(row["avg_processing_ms"] or 0.0)

        return {
            "total_inspections": total,
            "normal_products": normal,
            "defective_products": defect,
            "defect_detection_rate_pct": round(defect_rate, 2),
            "avg_processing_time_ms": round(avg_ms, 2),
        }

    def export_inspections_csv(self, output_path: Optional[Path | str] = None) -> str:
        """Export all stored inspections to CSV string (and optional file path)."""
        rows = self.get_inspections(limit=10000)
        fieldnames = [
            "inspection_id",
            "timestamp",
            "filename",
            "category",
            "model_used",
            "predicted_status",
            "anomaly_score",
            "threshold",
            "processing_time_ms",
            "suspicious_regions_count",
            "explanation",
        ]
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)
        csv_text = buf.getvalue()

        if output_path is not None:
            out = Path(output_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(csv_text, encoding="utf-8")
        return csv_text

    def record_experiment(
        self,
        experiment_id: str,
        model_architecture: str,
        category: str,
        image_size: int,
        seed: int,
        epochs: Optional[int] = None,
        optimizer: Optional[str] = None,
        learning_rate: Optional[float] = None,
        loss_function: Optional[str] = None,
        roc_auc: Optional[float] = None,
        precision: Optional[float] = None,
        recall: Optional[float] = None,
        f1_score: Optional[float] = None,
        pixel_auroc: Optional[float] = None,
        checkpoint_path: Optional[str] = None,
    ) -> None:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO experiments (
                    experiment_id, timestamp, model_architecture, category, image_size,
                    epochs, optimizer, learning_rate, loss_function, seed,
                    roc_auc, precision, recall, f1_score, pixel_auroc, checkpoint_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    experiment_id,
                    now,
                    model_architecture,
                    category,
                    int(image_size),
                    epochs,
                    optimizer,
                    learning_rate,
                    loss_function,
                    int(seed),
                    roc_auc,
                    precision,
                    recall,
                    f1_score,
                    pixel_auroc,
                    checkpoint_path,
                ),
            )
