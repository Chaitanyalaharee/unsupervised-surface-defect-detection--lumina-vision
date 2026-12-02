"""Phase 9 tests: SQLite inspection history, statistics, CSV export, and PDF report generation."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from src.database.database import InspectionDatabase
from src.database.report_generator import generate_inspection_pdf
from src.inference.predictor import PredictionResult


def test_database_crud_and_csv_export(tmp_path: Path) -> None:
    db = InspectionDatabase(tmp_path / "test_inspections.db")

    id1 = db.insert_inspection(
        filename="C:/Users/example/secret_folder/000.png",
        category="bottle",
        model_used="PatchCore",
        predicted_status="NORMAL",
        anomaly_score=0.25,
        threshold=0.50,
        processing_time_ms=42.1,
        suspicious_regions_count=0,
        explanation="Normal sample.",
    )
    id2 = db.insert_inspection(
        filename="001_broken.png",
        category="bottle",
        model_used="Autoencoder",
        predicted_status="POTENTIAL DEFECT",
        anomaly_score=0.91,
        threshold=0.40,
        processing_time_ms=31.5,
        suspicious_regions_count=2,
        explanation="Defect localized.",
    )

    stats = db.get_dashboard_stats()
    assert stats["total_inspections"] == 2
    assert stats["normal_products"] == 1
    assert stats["defective_products"] == 1
    assert stats["defect_detection_rate_pct"] == 50.0

    # Ensure filesystem path was stripped
    rec1 = db.get_inspection_by_id(id1)
    assert rec1 is not None
    assert rec1["filename"] == "000.png"

    filtered = db.get_inspections(status="POTENTIAL DEFECT")
    assert len(filtered) == 1
    assert filtered[0]["inspection_id"] == id2

    csv_path = tmp_path / "export.csv"
    csv_text = db.export_inspections_csv(csv_path)
    assert csv_path.is_file()
    assert "001_broken.png" in csv_text


def test_pdf_report_generation(tmp_path: Path) -> None:
    dummy_rgb = np.full((64, 64, 3), 120, dtype=np.uint8)
    dummy_map = np.zeros((64, 64), dtype=np.float32)
    dummy_map[16:32, 16:32] = 0.9

    res = PredictionResult(
        category="bottle",
        model_name="Autoencoder",
        status="POTENTIAL DEFECT",
        is_defective=True,
        anomaly_score=0.8123,
        threshold=0.4500,
        processing_time_ms=28.4,
        original_rgb=dummy_rgb,
        reconstructed_rgb=dummy_rgb,
        raw_map=dummy_map,
        normalized_map=dummy_map,
        heatmap_rgb=dummy_rgb,
        overlay_rgb=dummy_rgb,
        annotated_regions_rgb=dummy_rgb,
        suspicious_regions=[{"x": 16, "y": 16, "width": 16, "height": 16, "area_px": 256, "peak_intensity": 0.9}],
        explanation="Test PDF report explanation.",
    )
    out_pdf = tmp_path / "report.pdf"
    pdf_bytes = generate_inspection_pdf(
        result=res,
        inspection_id="INSP-TEST-001",
        inspection_date="2026-11-11 00:30:00 UTC",
        filename="001.png",
        output_path=out_pdf,
    )
    assert out_pdf.is_file()
    assert pdf_bytes.startswith(b"%PDF")
