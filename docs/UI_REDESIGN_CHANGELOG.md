# UI REDESIGN CHANGELOG — INDUSTRIAL AI VISION 2.0

## Summary
Upgraded the frontend from a flat 8-radio Streamlit dashboard to **INDUSTRIAL AI VISION 2.0** — a token-driven, 5-group dark industrial AI SaaS experience — while preserving 100% of existing PyTorch models, saved weights, evaluation results, and SQLite records.

---

## Files Changed & Added

### New Files
- `app/styles/tokens.py` — Central `DESIGN_TOKENS` dictionary (colours, typography, spacing, borders, shadows, radii, transitions).
- `app/pages/live_demo.py` — Dedicated **Live Demo Centre** with 4 interactive real-model demonstrations (DEMO A: Normal vs. Defective, DEMO B: Autoencoder Reconstruction, DEMO C: PatchCore Feature & Memory Bank, DEMO D: Heatmap & Localization Explorer).
- `docs/UI_DESIGN_SYSTEM.md` — Design system documentation.
- `docs/UI_REDESIGN_CHANGELOG.md` — This changelog.

### Updated Files
- `app/styles/theme.py` — Refactored to consume `DESIGN_TOKENS`; added glassmorphic panels, stepper chips, score-reveal & fade-in animations, responsive breakpoints, and `prefers-reduced-motion` support.
- `app/components/ui_helpers.py` — Added `navigate_to`, `render_breadcrumbs`, `render_step_progress`, `render_empty_state`, and updated `render_page_banner` and `render_status_badge`.
- `app/main.py` — Added SVG geometric logo, 5-group sidebar navigation (`OVERVIEW`, `INSPECTION`, `INTELLIGENCE`, `DATA MANAGEMENT`, `SYSTEM`), active page indicator, and collapsible `System Defaults & Readiness` panel.
- `app/pages/dashboard.py` — Added Hero section (`Redefining Industrial Quality Inspection with Artificial Intelligence.`), primary CTAs (`Start Inspection`, `Explore AI Models`, `Try Live Demo`), 5 real KPI cards, Model Availability vs. Dataset Coverage table, Evaluated Performance Summary, and Quick Navigation cards.
- `app/pages/inspection.py` — Implemented Guided 7-Step Inspection Workflow (`render_step_progress` + Previous/Next controls) integrated with a 3-column **Inspection Studio** (Left setup & sample gallery, Center visualization switcher without re-running inference, Right verdict + score/threshold progress bar + PDF/PNG exports).
- `app/pages/visualization.py` — Upgraded spatial localization studio with 4-panel view, interactive Plotly heatmap, and suspicious regions table.
- `app/pages/comparison.py` — Upgraded to **AI Model Explorer & Comparison** with architectural flow cards (explicitly clarifying ResNet18 is a frozen feature extractor, not a binary classifier), saved artifact indicators, and real benchmark metrics/plots.
- `app/pages/analytics.py` — Added Category & Model filters, explicit separation of Image-Level Detection vs. Pixel-Level Localization KPIs, ROC/PR curves, confusion matrices, per-defect recall, and Autoencoder loss curves.
- `app/pages/dataset_explorer.py` — Added Object/Texture filter, explicit `trained_autoencoder` & `trained_patchcore` columns alongside dataset availability, 85%/15% train/val split counts, and sample gallery.
- `app/pages/history.py` — Added date filter, record detail card with status badge, CSV export, and per-record PDF summary download (`_build_record_summary_pdf`).
- `app/pages/about.py` — Added visual architecture flow card and documentation index.
- `tests/test_phase8_app.py` — Updated to verify all 5 navigation groups and all 9 page modules.
- Replaced deprecated `use_container_width=True` with `width="stretch"` across `app/pages/` and `app/main.py`.

### Preserved Untouched
- `src/models/`, `src/training/`, `src/evaluation/`, `src/data/`, `src/database/database.py`, `src/database/report_generator.py`, `artifacts/`, `dataset/mvtec_ad/`, and `industrial_ai_vision.db` schema and existing records.
