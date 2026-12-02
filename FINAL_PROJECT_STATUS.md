# FINAL PROJECT STATUS — INDUSTRIAL AI VISION

**Project:** AI-Based Unsupervised Industrial Surface Defect Detection and Localization System Using Deep Learning  
**Date Verified:** 2026-11-12  

---

## 1. Completion Checklist

- [x] Project environment is configured (`.venv`, Python 3.11.4, PyTorch 2.15.0+cpu, torchvision 0.29.2+cpu, Streamlit 1.67.0, OpenCV, Scikit-learn, Plotly, fpdf2, python-pptx, Pytest).
- [x] Dataset can be loaded correctly (`MVTecDatasetManager` verified on real MVTec AD `bottle`).
- [x] Dataset exploration works (`reports/bottle_samples.png`, Dataset Explorer page).
- [x] Image preprocessing works (`ImagePreprocessor`, `validate_and_load_image`, `MVTecTorchDataset`).
- [x] Augmentation works (`CategoryAwareAugmentor`, `reports/bottle_augmentation.png`).
- [x] Autoencoder trains successfully (20 epochs on MVTec `bottle` normal images).
- [x] Autoencoder checkpoints save and reload (`best_model.pt`, `last_checkpoint.pt`, `metadata.json`).
- [x] PatchCore-style feature extraction works (`MultiScaleFeatureExtractor` using `ResNet18` `layer2` + `layer3`).
- [x] Normal feature memory bank is generated and saved (`memory_bank.npy`, 4,000 coreset patches).
- [x] Both models perform real inference (`AnomalyPredictor` verified on normal and defective `bottle` images).
- [x] Anomaly maps are generated (Gaussian-smoothed, validation-normalized heatmaps, overlays, contour bounding boxes).
- [x] Image-level evaluation works (ROC-AUC, PR-AUC, Precision, Recall, F1-score, Confusion Matrix).
- [x] Pixel-level evaluation works where masks are available (Pixel AUROC).
- [x] Model comparison is generated (`comparison_table.csv`, `evaluation_summary.json`, `roc_comparison.png`, `heatmap_comparison.png`).
- [x] Dashboard works (8-page Streamlit app verified via live server `/_stcore/health -> 200 ok`).
- [x] Image upload works (validated in `Image Inspection` page and `validate_and_load_image` tests).
- [x] Inspection results are genuine (computed from saved PyTorch/PatchCore artifacts, zero simulated values).
- [x] Inspection history works (SQLite `industrial_ai_vision.db` + CSV export).
- [x] Report export works (`fpdf2` PDF reports + PNG overlay download + CSV export).
- [x] Application runs without critical errors (`streamlit run app/main.py` -> HTTP `200 ok`).
- [x] Automated tests are executed (`pytest -v`: 16/16 passed).
- [x] Documentation is complete (`README.md`, `DEVELOPMENT_LOG.md`, `docs/PROJECT_REPORT.md`).
- [x] PPT is prepared (`reports/INDUSTRIAL_AI_VISION_Presentation_bottle.pptx`, 18 slides).
- [x] Viva preparation is complete (`docs/VIVA_PREPARATION.md`, 62 Q&As).
- [x] Final setup and execution instructions are verified.

---

## 2. Dataset Categories Supported

- **Configured in code (all 15 MVTec AD categories):**
  - *Object (10):* `bottle`, `cable`, `capsule`, `hazelnut`, `metal_nut`, `pill`, `screw`, `toothbrush`, `transistor`, `zipper`
  - *Texture (5):* `carpet`, `grid`, `leather`, `tile`, `wood`
- **Downloaded & Trained Locally:** `bottle` (`209` normal train, `20` normal test, `63` defective test across `broken_large`, `broken_small`, `contamination`; `0` missing masks; `0` corrupted files).
- **Remaining 14 Categories:** Supported via `scripts/download_mvtec.py --category <name>` (or `--category all`) and Google Colab GPU notebooks (`notebooks/03_autoencoder_training.ipynb`, `04_patchcore_training.ipynb`).

---

## 3. Model Training Status & Actual Evaluation Results (`bottle`)

Thresholds were calibrated strictly on held-out normal validation images (`31` samples from `train/good`), with `0` train/test path or hash overlap (`leakage_check.passed = true`).

| Model | Image Size | Image ROC-AUC | PR-AUC | Precision | Recall | F1-Score | Pixel AUROC | Threshold | Mean Latency (ms/img) | Artifact Size (MB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Convolutional Autoencoder** | 128×128 | 0.8349 | 0.9525 | 1.0000 | 0.6190 | 0.7647 | 0.7802 | 0.056544 | 95.74 | 32.604 |
| **PatchCore (ResNet18, 4k coreset)** | 256×256 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9808 | 0.382371 | 254.44 | 5.862 |

- **Autoencoder Per-Defect Recall:** `broken_large`: 60.0% (12/20), `broken_small`: 77.3% (17/22), `contamination`: 47.6% (10/21), `good`: 100.0% (20/20).
- **PatchCore Per-Defect Recall:** `broken_large`: 100.0% (20/20), `broken_small`: 100.0% (22/22), `contamination`: 100.0% (21/21), `good`: 100.0% (20/20).

---

## 4. Test Results

Command: `.\.venv\Scripts\python.exe -m pytest -v`  
Result: **16 passed in 82.83s** (0 failed, 0 skipped):
- `tests/test_phase1_env.py` (3/3)
- `tests/test_phase2_dataset.py` (3/3)
- `tests/test_phase3_preprocessing.py` (3/3)
- `tests/test_phase4_to_7_models.py` (3/3)
- `tests/test_phase8_app.py` (1/1)
- `tests/test_phase9_db_reports.py` (2/2)
- `tests/test_phase10_integration.py` (1/1)

Live server check: `streamlit run app/main.py --server.port 8511 --server.headless true` -> `http://localhost:8511/_stcore/health` returned `200 ok`.

---

## 5. Known Limitations & Incomplete / Optional Items

- **Local CPU Hardware:** No NVIDIA CUDA GPU is present locally (`CUDA available: False`), so Autoencoder training used a CPU-compatible `128x128` configuration (20 epochs) and PatchCore used `4,000` coreset patches (`torch_cdist` backend because `faiss-cpu` is optional/not installed on Windows Python 3.11). Full 15-category `256x256` training is supported via the provided Colab GPU notebooks.
- **Autoencoder Generalization:** As observed in the `bottle` evaluation (`0.6190` recall vs `1.0000` for PatchCore), the Convolutional Autoencoder can partially reconstruct subtle contamination/breaks, lowering recall relative to pretrained CNN feature matching.
- **Academic Scope:** MVTec AD benchmark results do not certify commercial or safety-critical factory deployment without site-specific qualification.

---

## 6. Exact Application Startup Instructions

```powershell
cd "c:\Users\balin\OneDrive\Desktop\computer vision"
.\.venv\Scripts\Activate.ps1
streamlit run app/main.py
```
Then open the local URL printed by Streamlit (typically `http://localhost:8501`) in your browser.
