# DEVELOPMENT LOG — INDUSTRIAL AI VISION

**Project:** AI-Based Unsupervised Industrial Surface Defect Detection and Localization System Using Deep Learning  
**Dataset:** MVTec Anomaly Detection (MVTec AD)  
**Environment:** Windows 11, Python 3.11.4 (`.venv`), CPU-first local execution with Google Colab GPU training support

---

## Phase 1: Project Initialization & Environment Inspection
- **Status:** Completed & Verified
- **Implemented:**
  - Created modular directory hierarchy (`app/`, `src/`, `notebooks/`, `dataset/`, `artifacts/`, `reports/`, `tests/`, `scripts/`, `docs/`, `.streamlit/`).
  - Created `.gitignore`, `requirements.txt`, `pytest.ini`, `src/utils/config.py`, `src/utils/seed.py`, `src/utils/logger.py`, and `scripts/check_env.py`.
- **Verification:**
  - `scripts/check_env.py` verified Python 3.11.4, PyTorch `2.15.0+cpu`, torchvision `0.29.2+cpu`, OpenCV `4.11.0`, Pillow `13.0.0`, Pandas `3.0.6`, Scikit-learn `1.9.1`, Matplotlib `3.11.2`, Plotly `7.1.0`, Streamlit `1.67.0`, fpdf2 `2.9.0`, python-pptx `1.0.2`, Pytest `9.2.0`.
  - `tests/test_phase1_env.py`: 3/3 passed.

---

## Phase 2: Dataset Acquisition & Exploration
- **Status:** Completed & Verified
- **Implemented:**
  - `src/data/dataset_loader.py` (`MVTecDatasetManager`, `SampleRecord`, `CategorySummary`, `create_category_sample_grid`).
  - `scripts/download_mvtec.py` supporting streaming category extraction (`mode="r|xz"`), local `.tar.xz` extraction, and integrity verification.
- **Verification:**
  - Extracted real MVTec AD `bottle` category (`train_good=209`, `test_good=20`, `test_defect=63` across `broken_large:20`, `broken_small:22`, `contamination:21`, `missing_masks=0`, `corrupted_files=0`, `900x900`).
  - Saved `reports/bottle_samples.png`.
  - `tests/test_phase2_dataset.py`: 3/3 passed.

---

## Phase 3: Image Preprocessing & Category-Aware Augmentation
- **Status:** Completed & Verified
- **Implemented:**
  - `src/data/preprocessing.py` (`validate_and_load_image`, `ImagePreprocessor`, `MVTecTorchDataset` with `cache_images` option).
  - `src/data/augmentation.py` (`CategoryAwareAugmentor`, `_estimate_border_fill`, `save_augmentation_comparison`).
- **Verification:**
  - Visually verified `reports/bottle_augmentation.png` (clean border-median fill without dark rotation corners).
  - `tests/test_phase3_preprocessing.py`: 3/3 passed.

---

## Phases 4–7: Autoencoder, PatchCore, Inference & Quantitative Evaluation
- **Status:** Completed & Verified on Real MVTec AD `bottle`
- **Implemented:**
  - `src/models/autoencoder.py` (`ConvolutionalAutoencoder`, `AutoencoderConfig`, `compute_reconstruction_loss`, `compute_pixel_error_map`).
  - `src/models/feature_extractor.py` (`MultiScaleFeatureExtractor` using frozen `ResNet18` `layer2` + `layer3` with 3×3 local pooling and L2 normalization).
  - `src/models/patchcore.py` (`PatchCoreDetector`, vectorized BLAS `greedy_coreset_subsampling`, FAISS with exact chunked `torch.cdist` fallback).
  - `src/training/calibration.py`, `src/training/train_autoencoder.py`, `src/training/train_patchcore.py`.
  - `src/inference/anomaly_maps.py`, `src/inference/predictor.py`.
  - `src/evaluation/metrics.py`, `src/evaluation/comparison.py`.
- **Real MVTec AD `bottle` Results (Validation-Only Thresholds, Zero Data Leakage):**
  - **Convolutional Autoencoder** (`20` epochs, `128x128`, `base_channels=24`, `latent_channels=96`, `best_val_loss=0.012316`, `threshold=0.056544`):
    - Image ROC-AUC: `0.8349` | PR-AUC: `0.9525` | Precision: `1.0000` | Recall: `0.6190` | F1: `0.7647` | Pixel AUROC: `0.7802` | Latency: `95.74 ms/img`
  - **PatchCore (`ResNet18`)** (`256x256`, `4000` coreset patches, `torch_cdist`, `threshold=0.382371`):
    - Image ROC-AUC: `1.0000` | PR-AUC: `1.0000` | Precision: `1.0000` | Recall: `1.0000` | F1: `1.0000` | Pixel AUROC: `0.9808` | Latency: `254.44 ms/img`
- **Bugs Fixed:**
  - Fixed PatchCore calibration lookup in `comparison.py` and `predictor.py` (`val_score_stats` fallback) and calibration-aware heatmap upper normalization (`max(pixel_ref_max * 2.0, threshold * 1.6, smoothed.max())`) after visual inspection of `heatmap_comparison.png`.

---

## Phases 8–11: Streamlit Dashboard, SQLite, PDF Reports & Testing
- **Status:** Completed & Verified
- **Implemented:**
  - 8-page dark industrial Streamlit application under `app/` (`main.py`, `styles/theme.py`, `components/ui_helpers.py`, 8 page modules) + `run_app.py` + `.streamlit/config.toml`.
  - `src/database/database.py` & `src/database/report_generator.py`.
- **Verification:**
  - Verified live local inference on real MVTec `bottle` (`test/good/000.png` -> `NORMAL`, `0.28892`; `test/broken_large/000.png` -> `POTENTIAL DEFECT`, `0.73336`, `1` region, PDF report saved).
  - Full `pytest -v` suite: **16/16 tests passed**.

---

## Phases 12–13: Documentation, Notebooks, PPT, Viva & Final Verification
- **Status:** Completed & Verified
- **Implemented:**
  - 5 Jupyter/Colab notebooks in `notebooks/` (`01_dataset_exploration.ipynb` through `05_model_evaluation.ipynb`).
  - `docs/PROJECT_REPORT.md` (31-section academic report with real MVTec `bottle` tables).
  - `reports/INDUSTRIAL_AI_VISION_Presentation_bottle.pptx` (18-slide academic PPT with actual plots & numbers).
  - `docs/VIVA_PREPARATION.md` (62 technical Q&As, formulas, 2-min & 5-min pitches).
  - `README.md` & `FINAL_PROJECT_STATUS.md`.
