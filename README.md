# INDUSTRIAL AI VISION

**Intelligent Visual Inspection. Smarter Manufacturing.**

An end-to-end **Unsupervised Industrial Surface Defect Detection and Localization System** built with PyTorch, torchvision, OpenCV, Scikit-learn, SQLite, and Streamlit on the **MVTec Anomaly Detection (MVTec AD)** benchmark.

---

## Key Capabilities

- **Unsupervised Normal-Only Learning:** Models train exclusively on defect-free (`train/good`) images without requiring labeled defect datasets.
- **Dual Deep Learning Models:**
  - **Model A — Convolutional Autoencoder:** 5-stage PyTorch encoder-decoder with bilinear upsampling, MSE + L1 reconstruction loss, and pixel-wise error maps.
  - **Model B — PatchCore-Style Detector:** Frozen multi-scale `ResNet18` (`layer2` + `layer3`) local patch embeddings, greedy k-center coreset memory bank, and nearest-neighbor distance scoring (`FAISS` if installed, exact chunked `torch.cdist` fallback).
- **Anti-Leakage & Validation-Only Thresholding:** Deterministic `train`/`val` split strictly within `train/good`, automated path/hash leakage verification, and threshold calibration (`max(mean + 3·std, p99)`) without touching test labels.
- **Category-Aware Augmentation:** Preserves defect semantics across all 15 MVTec AD object and texture categories.
- **INDUSTRIAL AI VISION 2.0 Dashboard (5 Groups · 9 Views):**
  - *OVERVIEW:* Dashboard (hero, real KPIs, availability & coverage, quick actions)
  - *INSPECTION:* Live Inspection (guided 7-step workflow + 3-column studio), Anomaly Visualization, Live Demo Centre (4 interactive real-model demos)
  - *INTELLIGENCE:* AI Models (architectures & side-by-side comparison), Performance Analytics (image-level & pixel-level diagnostics)
  - *DATA MANAGEMENT:* Dataset Explorer (all 15 categories + masks + augmentation), Inspection History (SQLite + CSV + PDF)
  - *SYSTEM:* About and Documentation
- **PDF & CSV Reporting:** Generates downloadable PDF inspection reports with visual heatmaps and technical explanations.

---

## Project Structure

```text
├── app/                    # 8-page Streamlit industrial dashboard
├── src/
│   ├── data/               # MVTec AD loader, preprocessing, category-aware augmentation
│   ├── models/             # ConvolutionalAutoencoder, MultiScaleFeatureExtractor, PatchCoreDetector
│   ├── training/           # Training pipelines & validation-only calibration
│   ├── inference/          # Anomaly map smoothing, overlays, contour localization, AnomalyPredictor
│   ├── evaluation/         # Image/Pixel ROC-AUC, PR, F1, confusion matrix, comparison runner
│   ├── database/           # SQLite history & fpdf2 PDF report generator
│   └── utils/              # Config, seeding, structured logger
├── notebooks/              # 5 reproducible Jupyter/Colab notebooks
├── scripts/                # Environment check, dataset download, notebook & doc generators
├── dataset/mvtec_ad/       # MVTec AD categories (ignored by Git)
├── artifacts/              # Saved weights, memory banks, evaluation summaries
├── reports/                # Generated figures & PDF inspection reports
├── tests/                  # Automated Pytest unit & integration suite
├── requirements.txt
└── run_app.py
```

---

## Local Setup & Execution (Windows / Linux / macOS)

### 1. Python Environment (Python 3.11)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# CPU-only PyTorch (if no CUDA GPU is installed locally):
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```
Verify environment:
```powershell
python scripts/check_env.py
```

### 2. MVTec AD Dataset Setup
Download from the official portal (CC BY-NC-SA 4.0 non-commercial research license):
- https://www.mvtec.com/company/research/datasets/mvtec-ad

Or download and extract the starter `bottle` category automatically:
```powershell
python scripts/download_mvtec.py --category bottle
```
Or extract a locally downloaded `.tar.xz` archive:
```powershell
python scripts/download_mvtec.py --archive path/to/mvtec_anomaly_detection.tar.xz --category all
```

### 3. Train Models
```powershell
# Train Convolutional Autoencoder (e.g., bottle)
python -m src.training.train_autoencoder --category bottle --epochs 30 --batch-size 16

# Build PatchCore Memory Bank (ResNet18)
python -m src.training.train_patchcore --category bottle --backbone resnet18 --coreset-ratio 0.15
```

### 4. Evaluate & Compare Models
```powershell
python -m src.evaluation.comparison --category bottle
```

### 5. Launch the Dashboard
```powershell
streamlit run app/main.py
# Or:
python run_app.py
```

### 6. Run Automated Tests
```powershell
pytest -v
```

---

## Training on Google Colab GPU & Transferring Artifacts Locally

1. Upload or clone the repository in Google Colab (with GPU Runtime enabled).
2. Run `notebooks/03_autoencoder_training.ipynb` and `notebooks/04_patchcore_training.ipynb` (or run the CLI training scripts on all desired categories).
3. Download the generated folders from Colab:
   - `artifacts/autoencoder/<category>/` (`best_model.pt`, `metadata.json`, `training_history.json`)
   - `artifacts/patchcore/<category>/` (`memory_bank.npy`, `metadata.json`)
   - `artifacts/experiment_results/<category>/` (`evaluation_summary.json`, `comparison_table.csv`, plots)
4. Place them into the matching `artifacts/` directories on your local machine. The Streamlit dashboard automatically detects and loads them for local CPU/GPU inference.

---

## Troubleshooting

- **Missing model artifacts warning in UI:** Train the selected category locally or copy its folder into `artifacts/autoencoder/<category>/` or `artifacts/patchcore/<category>/`.
- **FAISS unavailable on Windows:** The PatchCore detector automatically falls back to exact chunked Euclidean search via `torch.cdist` with identical distance semantics.
- **OneDrive sync slowdowns:** If running on Windows inside OneDrive, exclude `.venv/` from active syncing or place the workspace outside OneDrive for faster training I/O.
