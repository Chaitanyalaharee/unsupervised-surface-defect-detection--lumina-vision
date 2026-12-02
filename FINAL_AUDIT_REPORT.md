# FINAL AUDIT REPORT — INDUSTRIAL AI VISION

**Audit Date:** 2026-11-12  
**Project:** AI-Based Unsupervised Industrial Surface Defect Detection and Localization System Using Deep Learning  
**Workspace:** `c:\Users\balin\OneDrive\Desktop\computer vision`  

---

## 1. Executive Verdict

**Yes — the core project is complete, verified, and operational.**  
All deep learning pipelines, dataset integrity/anti-leakage checks, validation-calibrated evaluation, 8-page Streamlit application, SQLite inspection history, PDF/CSV reporting, automated tests, Jupyter/Colab notebooks, academic report, 18-slide PPTX, and viva preparation guide are implemented and verified.

**Scope Boundary (Transparently Reported):**
- **MVTec AD `bottle` category** is downloaded, trained (both Convolutional Autoencoder and PatchCore `ResNet18`), and evaluated locally on CPU.
- **Remaining 14 MVTec AD categories** (`cable`, `capsule`, `hazelnut`, `metal_nut`, `pill`, `screw`, `toothbrush`, `transistor`, `zipper`, `carpet`, `grid`, `leather`, `tile`, `wood`) are **not** downloaded or trained locally; they are supported in code via `src/utils/config.py`, `scripts/download_mvtec.py`, and the Colab GPU notebooks in `notebooks/`.

---

## 2. Completed Features

- **Environment & Configuration:** `.venv` (Python `3.11.4`, PyTorch `2.15.0+cpu`, torchvision `0.29.2+cpu`, OpenCV `4.11.0`, Scikit-learn `1.9.1`, Matplotlib `3.11.2`, Plotly `7.1.0`, Streamlit `1.67.0`, pyarrow `19.0.1`, fpdf2 `2.9.0`, python-pptx `1.0.2`, Pytest `9.2.0`).
- **Dataset Management & Anti-Leakage (`src/data/dataset_loader.py`):** Reads MVTec AD structure, checks image integrity, matches ground-truth masks, enforces deterministic `train`/`val` splitting within `train/good`, and verifies zero path/SHA-256 hash overlap (`verify_no_data_leakage`).
- **Preprocessing & Category-Aware Augmentation (`src/data/preprocessing.py`, `src/data/augmentation.py`):** Extension/size/decode validation, `unit` (`[0, 1]`) and `imagenet` normalization, and geometry-safe training augmentation with border-median fill (`_estimate_border_fill`).
- **Deep Learning Models (`src/models/`, `src/training/`):**
  - `ConvolutionalAutoencoder` trained on normal `bottle` images only (`20` epochs, `128×128`, `base_channels=24`, `latent_channels=96`, `0.7·MSE + 0.3·L1`), saving `best_model.pt`, `last_checkpoint.pt`, `training_history.json`, `training_loss_curve.png`, and `metadata.json`.
  - `PatchCoreDetector` using frozen `ResNet18` (`layer2` + `layer3`, 384-D locally pooled L2-normalized patch embeddings), vectorized greedy k-center coreset subsampling (`4,000` patches), and exact chunked `torch.cdist` nearest-neighbor fallback (`FAISS` supported if installed), saving `memory_bank.npy` and `metadata.json`.
- **Inference & Localization (`src/inference/`):** `AnomalyPredictor` reloads saved artifacts across restarts, computes Gaussian-smoothed anomaly maps normalized against validation bounds, renders heatmaps/overlays/contour bounding boxes, and generates explanations.
- **Database & Reports (`src/database/`):** Parameterized SQLite `InspectionDatabase` (`inspections` and `experiments` tables), CSV export, and `fpdf2` PDF inspection reports.
- **8-Page Streamlit Dashboard (`app/`):** `Overview Dashboard`, `Image Inspection`, `Anomaly Visualization`, `Model Comparison`, `Performance Analytics`, `Inspection History`, `Dataset Explorer`, and `About the Project`.
- **Documentation & Deliverables:** `README.md`, `DEVELOPMENT_LOG.md`, `FINAL_PROJECT_STATUS.md`, `docs/PROJECT_REPORT.md`, `docs/VIVA_PREPARATION.md` (62 Q&As), `reports/INDUSTRIAL_AI_VISION_Presentation_bottle.pptx` (18 slides), 5 notebooks in `notebooks/`, and `industrial-ai-vision.zip` (444 files, 188.74 MB).

---

## 3. Incomplete / Optional Items

- **14 Remaining MVTec AD Categories:** Not trained locally due to CPU time and storage constraints; ready for Colab GPU execution using `notebooks/03_autoencoder_training.ipynb` and `notebooks/04_patchcore_training.ipynb`.
- **Optional `faiss-cpu` Acceleration:** Not installed on Windows Python 3.11; PatchCore uses exact chunked `torch.cdist` fallback with identical Euclidean distance results.
- **Live 8-Page Interactive Browser Click-Through:** On the final audit run, the browser subagent's navigation to `http://localhost:8501` timed out waiting for the user origin-permission prompt (`BLOCKED / ORIGIN_PERMISSION_REQUIRED`). Earlier in the session, `Overview Dashboard` was visually verified live in the browser (`final_step_24.png`), and all 8 page modules were verified via `pytest` (`tests/test_phase8_app.py`).

---

## 4. Actual Test Results

- **Full Pytest Suite (`.\.venv\Scripts\python.exe -m pytest -v`):** **16 passed in 118.85s** (0 failed, 0 skipped):
  - `tests/test_phase1_env.py` (3/3)
  - `tests/test_phase2_dataset.py` (3/3)
  - `tests/test_phase3_preprocessing.py` (3/3)
  - `tests/test_phase4_to_7_models.py` (3/3)
  - `tests/test_phase8_app.py` (1/1)
  - `tests/test_phase9_db_reports.py` (2/2)
  - `tests/test_phase10_integration.py` (1/1)
- **Live Inference & Edge-Case Audit (`audit_check.py`):**
  - `Autoencoder` on `bottle`: `good` -> `NORMAL` (`0.03668 < 0.05654`), `broken_large` -> `NORMAL` (`0.04235 < 0.05654`), `broken_small` -> `NORMAL` (`0.05173 < 0.05654`), `contamination` -> `POTENTIAL DEFECT` (`0.06399 > 0.05654`, `1` region).
  - `PatchCore` on `bottle`: `good` -> `NORMAL` (`0.28892 < 0.38237`), `broken_large` -> `POTENTIAL DEFECT` (`0.73336 > 0.38237`, `1` region), `broken_small` -> `POTENTIAL DEFECT` (`0.48074 > 0.38237`, `1` region), `contamination` -> `POTENTIAL DEFECT` (`0.71267 > 0.38237`, `1` region).
  - External non-square JPG (`180×320`) resized and scored cleanly (`shape=(256, 256, 3)`).
  - Invalid `.txt`, corrupt `.png`, and untrained `cable` category raised `ImageValidationError` / `ModelArtifactUnavailableError` cleanly without crashing.
  - SQLite stats (`total_inspections=2`, `normal=1`, `defective=1`), CSV export (`3` lines), and PDF generation (`34,913` bytes, valid `%PDF`) verified.
- **Static & Leakage Checks:**
  - Hardcoded `C:\Users` / `C:/Users` path scan across `src/`, `app/`, `scripts/`, `notebooks/`: `0` hits.
  - Real `bottle` split leakage check: `passed=True` (`train=178`, `val=31`, `test=83`, `0` path overlaps, `0` SHA-256 hash overlaps).

---

## 5. Bugs Found & Fixed During Development and Audit

1. **Expired MVTec `mydrive.ch` URL (404):** Updated `scripts/download_mvtec.py` to stream-extract categories from the HuggingFace MVTec AD archive (`mode="r|xz"`).
2. **Matplotlib `TkAgg` crash in headless runs:** Added `matplotlib.use("Agg")` across plotting modules.
3. **Black rotation corners on white-background `bottle` augmentations:** Added border-median background fill (`_estimate_border_fill`) in `src/data/augmentation.py`.
4. **PatchCore `calibration` lookup mismatch:** Fixed `comparison.py` and `predictor.py` to read `val_score_stats` and use calibration-aware upper normalization so normal heatmaps remain cool blue/cyan.
5. **Slow CPU coreset selection:** Vectorized `greedy_coreset_subsampling` in `src/models/patchcore.py` using precomputed squared norms and BLAS dot products.
6. **Live UI `pyarrow` / NumPy 1.26.4 `ImportError` & duplicate sidebar nav:** Downgraded `pyarrow` to `19.0.1` (`<20.0.0` in `requirements.txt`) and added `showSidebarNavigation = false` in `.streamlit/config.toml`.
7. **Colab notebook working directory & report consistency:** Updated `scripts/create_notebooks.py` to auto-detect repo root on Colab/local and updated `scripts/generate_academic_report.py` so `PROJECT_REPORT.md` matches the exact CPU `128×128` Autoencoder config and test setup.

---

## 6. Dataset Coverage & Model Evaluation Results (`bottle`)

| Category | Type | Available | Train Normal | Test Normal | Test Defect | Missing Masks | Corrupted |
|---|---|---|---:|---:|---:|---:|---:|
| `bottle` | object | True | 209 | 20 | 63 (`broken_large:20`, `broken_small:22`, `contamination:21`) | 0 | 0 |
| Remaining 14 categories | object/texture | False (on demand) | 0 | 0 | 0 | 0 | 0 |

| Model | Image Size | Image ROC-AUC | PR-AUC | Precision | Recall | F1-Score | Pixel AUROC | Threshold | Latency (ms/img) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Convolutional Autoencoder** | 128×128 | 0.8349 | 0.9525 | 1.0000 | 0.6190 | 0.7647 | 0.7802 | 0.056544 | 95.74 |
| **PatchCore (ResNet18)** | 256×256 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9808 | 0.382371 | 254.44 |

---

## 7. Remaining Optional Tasks

- Download and train the remaining 14 MVTec AD categories on Google Colab GPU if multi-category benchmarks are desired.
- Replace Streamlit `use_container_width=True` with `width="stretch"` in `app/pages/` when convenient to silence Streamlit 1.67 deprecation notices.
- Re-create `industrial-ai-vision.zip` if you want the updated `FINAL_AUDIT_REPORT.md`, `notebooks/`, and `docs/PROJECT_REPORT.md` included in the zip archive.

---

## 8. Final Execution Instructions

```powershell
cd "c:\Users\balin\OneDrive\Desktop\computer vision"
.\.venv\Scripts\Activate.ps1
streamlit run app/main.py
```
Open **http://localhost:8501** in your browser.
