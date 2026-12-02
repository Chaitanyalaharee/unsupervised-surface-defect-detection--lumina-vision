# UI TEST REPORT — INDUSTRIAL AI VISION 2.0

**Test Date:** 2026-11-12  
**Environment:** `.venv` (Python `3.11.4`, Streamlit `1.67.0`, PyTorch `2.15.0+cpu`, pyarrow `19.0.1`)

---

## 1. Automated Pytest Suite (`.\.venv\Scripts\python.exe -m pytest -v`)
- **Result:** **16 passed, 0 failed** in `88.37s`.
- Verified `tests/test_phase8_app.py::test_app_modules_and_services_import`:
  - Confirmed `5` navigation groups (`OVERVIEW`, `INSPECTION`, `INTELLIGENCE`, `DATA MANAGEMENT`, `SYSTEM`) and `9` views (`Dashboard`, `Live Inspection`, `Anomaly Visualization`, `Live Demo Centre`, `AI Models`, `Performance Analytics`, `Dataset Explorer`, `Inspection History`, `About and Documentation`).
  - Confirmed all 9 page modules import cleanly and expose callable `render_*` entry points.
- Verified real Autoencoder & PatchCore inference, preprocessing/validation, dataset loading, anti-leakage checks, anomaly map rendering, evaluation metrics, SQLite CRUD/CSV export, PDF report generation, and invalid-input/missing-weights edge cases across `test_phase1_env.py` through `test_phase10_integration.py`.

---

## 2. Live Server & Component Verification
- **Streamlit Server (`task-754`):** Running `streamlit run app/main.py --server.port 8501 --server.headless true`.
- **Deprecated Argument Cleanup:** Replaced `use_container_width=True` with `width="stretch"` across `app/main.py` and `app/pages/` to eliminate Streamlit 1.67 deprecation warnings.
- **Preserved Backend & Data:** Verified existing `artifacts/autoencoder/bottle/`, `artifacts/patchcore/bottle/`, `artifacts/experiment_results/bottle/`, and `industrial_ai_vision.db` remain intact without retraining or schema changes.

---

## 3. Limitations & Notes
- Only `bottle` has trained Autoencoder and PatchCore artifacts locally; the remaining 14 MVTec AD categories display clear unavailability notices in `Live Inspection`, `Live Demo Centre`, `AI Models`, `Performance Analytics`, and `Dataset Explorer` until trained.
- Interactive multi-page browser click-through on the newly redesigned 2.0 views is ready for manual inspection at `http://localhost:8501`.
