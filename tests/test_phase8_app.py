"""Phase 8 & 10 tests: Streamlit 2.0 application startup, navigation groups, and page modules."""

from __future__ import annotations

import importlib
from pathlib import Path

from src.database.database import InspectionDatabase
from src.inference.predictor import AnomalyPredictor


def test_app_modules_and_services_import(tmp_path: Path) -> None:
    import app.main as app_main

    assert len(app_main.NAV_GROUPS) == 5
    assert len(app_main.PAGES) == 9

    page_modules = [
        ("app.pages.dashboard", "render_dashboard_page"),
        ("app.pages.inspection", "render_inspection_page"),
        ("app.pages.visualization", "render_visualization_page"),
        ("app.pages.live_demo", "render_live_demo_page"),
        ("app.pages.comparison", "render_comparison_page"),
        ("app.pages.analytics", "render_analytics_page"),
        ("app.pages.dataset_explorer", "render_dataset_explorer_page"),
        ("app.pages.history", "render_history_page"),
        ("app.pages.about", "render_about_page"),
    ]
    for mod_name, fn_name in page_modules:
        mod = importlib.import_module(mod_name)
        assert callable(getattr(mod, fn_name)), f"Missing {fn_name} in {mod_name}"

    db = InspectionDatabase(tmp_path / "ui_test.db")
    predictor = AnomalyPredictor()
    assert db.get_dashboard_stats()["total_inspections"] == 0
    assert isinstance(predictor.is_model_available("bottle", "PatchCore"), bool)
