# FINAL YEAR PROJECT REPORT

## 1. Title Page
**Project Title:** AI-Based Unsupervised Industrial Surface Defect Detection and Localization System Using Deep Learning  
**Short Name:** INDUSTRIAL AI VISION  
**Tagline:** Intelligent Visual Inspection. Smarter Manufacturing.  
**Domain:** Deep Learning, Computer Vision, Industrial Automation & Quality Control  
**Benchmark Dataset:** MVTec Anomaly Detection (MVTec AD)  

---

## 2. Certificate (Placeholder)
> *This is to certify that the project work entitled **"AI-Based Unsupervised Industrial Surface Defect Detection and Localization System Using Deep Learning (INDUSTRIAL AI VISION)"** is a bonafide record of work carried out in partial fulfillment of the requirements for the award of the degree.*  
> **Supervisor Signature:** ________________________ &nbsp;&nbsp;&nbsp; **Head of Department:** ________________________  

---

## 3. Declaration (Placeholder)
> *I hereby declare that the project work presented in this report is original work implemented in Python/PyTorch and evaluated strictly on the MVTec AD benchmark without fabricated results or metrics.*  
> **Student Signature:** ________________________ &nbsp;&nbsp;&nbsp; **Date:** ________________________  

---

## 4. Acknowledgement
Gratitude is extended to the academic supervisor, department faculty, and the authors of the MVTec AD benchmark dataset (Bergmann et al., 2019) and open-source PyTorch, torchvision, OpenCV, Scikit-learn, and Streamlit communities.

---

## 5. Abstract
Manual surface quality inspection in industrial manufacturing is labor-intensive, inconsistent, and poorly suited to high-speed production lines. Supervised computer vision systems require exhaustive labeled defect examples, which are rarely available in real factories where defects are infrequent and varied. This project presents **INDUSTRIAL AI VISION**, an end-to-end unsupervised surface defect detection and localization system trained exclusively on defect-free (`good`) product images from the MVTec AD benchmark. Two distinct unsupervised paradigms are implemented, verified, and compared: (1) a PyTorch **Convolutional Autoencoder** trained with combined MSE + L1 reconstruction loss, and (2) a **PatchCore-style** feature memory-bank detector extracting multi-scale `ResNet18` (`layer2` + `layer3`) embeddings with greedy k-center coreset subsampling and Euclidean nearest-neighbor matching. Decision thresholds are calibrated strictly on held-out normal validation images without touching test labels. The trained models drive an 8-page dark-mode Streamlit dashboard backed by SQLite audit logging and downloadable PDF/CSV inspection reports.

---

## 6. Table of Contents
1. Title Page  
2. Certificate  
3. Declaration  
4. Acknowledgement  
5. Abstract  
6. Table of Contents  
7. Introduction  
8. Problem Statement  
9. Objectives  
10. Literature Review  
11. Existing System  
12. Proposed System  
13. System Requirements  
14. Dataset Description  
15. Methodology  
16. System Architecture  
17. Data Preprocessing  
18. Data Augmentation  
19. Autoencoder Architecture  
20. PatchCore Architecture  
21. Implementation Details  
22. Experimental Setup  
23. Evaluation Metrics  
24. Results and Analysis  
25. Model Comparison  
26. Application Screenshots & Artifacts  
27. Testing  
28. Limitations  
29. Future Scope  
30. Conclusion  
31. References  

---

## 7. Introduction
Surface quality assurance is critical across glass, automotive, pharmaceutical, electronics, and textile manufacturing. Automated Optical Inspection (AOI) using deep learning allows cameras to identify surface irregularities consistently. By framing inspection as **unsupervised anomaly detection**, the system learns normal appearance patterns once and detects arbitrary deviations without needing prior defect annotations.

---

## 8. Problem Statement
Develop a modular, reproducible AI inspection platform capable of classifying previously unseen industrial product images as **NORMAL** or **POTENTIAL DEFECT**, localizing suspicious defect regions via spatial anomaly heatmaps, comparing reconstruction-based and feature-matching models quantitatively, and logging inspections in an interactive dashboard.

---

## 9. Objectives
1. Implement an integrity-checked MVTec AD dataset loader with anti-leakage verification.
2. Build deterministic preprocessing and category-aware training augmentation pipelines.
3. Implement and train a PyTorch Convolutional Autoencoder on normal images only.
4. Implement a genuine PatchCore-style multi-scale ResNet18 memory-bank detector.
5. Calibrate decision thresholds strictly on normal validation data.
6. Compare both models using ROC-AUC, PR-AUC, Precision, Recall, F1, Pixel AUROC, and latency.
7. Build an 8-page Streamlit industrial dashboard with SQLite history and PDF/CSV reporting.

---

## 10. Literature Review
- **Bergmann et al. (2019)** introduced the **MVTec AD** benchmark covering 15 object and texture categories with pixel-precise ground-truth masks, establishing standard image-level and pixel-level unsupervised anomaly benchmarks.
- **Bergmann et al. (2019b)** demonstrated structural similarity (SSIM) and convolutional autoencoders for surface defect segmentation, highlighting reconstruction over-generalization challenges.
- **Roth et al. (2022)** proposed **PatchCore**, combining mid-level locally aware ImageNet CNN patch representations with greedy coreset subsampling and nearest-neighbor scoring to achieve strong anomaly detection and localization.
- **He et al. (2016)** introduced Residual Networks (**ResNet**), enabling rich hierarchical visual representations via skip connections.

---

## 11. Existing System
Traditional manufacturing relies on:
- **Manual Inspection:** Prone to inspector fatigue, high labor cost, and subjective judgment.
- **Classical Edge/Threshold Filters:** Sensitive to specular highlights, ambient illumination drift, and normal texture variation.
- **Supervised Defect Classifiers:** Require large labeled datasets for every defect subclass and fail on novel defects.

---

## 12. Proposed System
**INDUSTRIAL AI VISION** learns exclusively from normal (`train/good`) images, supports all 15 MVTec AD categories (verified initially on `bottle`), compares Convolutional Autoencoder and PatchCore side by side, prevents train/test data leakage, and provides real-time local inference via saved model artifacts.

---

## 13. System Requirements
- **Hardware:** CPU execution verified locally (Intel/AMD x86_64, >=8 GB RAM); optional NVIDIA CUDA GPU (supported locally and via Google Colab notebooks for multi-category training).
- **Software:** Windows 11 / Linux, Python 3.11.4, PyTorch, torchvision, OpenCV, Pillow, NumPy, Pandas, Scikit-learn, Matplotlib, Plotly, Streamlit, SQLite, fpdf2, python-pptx, Pytest.

---

## 14. Dataset Description
MVTec AD comprises 10 object categories (`bottle`, `cable`, `capsule`, `hazelnut`, `metal_nut`, `pill`, `screw`, `toothbrush`, `transistor`, `zipper`) and 5 texture categories (`carpet`, `grid`, `leather`, `tile`, `wood`). Currently available local dataset statistics:

| category | type | available | train_good | test_good | test_defect | defect_classes | defect_breakdown | missing_masks | corrupted_files | dimensions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bottle | object | True | 209 | 20 | 63 | 3 | broken_large:20, broken_small:22, contamination:21 | 0 | 0 | - |

---

## 15. Methodology
1. **Scan & Verify:** Validate every PNG/image and match `ground_truth/<defect>/*_mask.png` without altering original files.
2. **Anti-Leakage Split:** Split `train/good` deterministically into `train` (85%) and `val` (15%); isolate `test/` strictly for final evaluation.
3. **Train Normal-Only Models:** Train Autoencoder and build PatchCore coreset memory bank exclusively on `train`.
4. **Validation Calibration:** Compute normal `val` scores and calibrate threshold `max(mean + 3·std, p99)` without using test labels.
5. **Test Evaluation & UI Serving:** Evaluate on `test/` and expose saved artifacts in the Streamlit dashboard.

---

## 16. System Architecture
Modular separation under `src/` (`data/`, `models/`, `training/`, `inference/`, `evaluation/`, `database/`, `utils/`), `app/` (8 Streamlit pages + dark theme CSS + UI components), `notebooks/`, `scripts/`, and `tests/`.

---

## 17. Data Preprocessing
`ImagePreprocessor` (`src/data/preprocessing.py`) enforces file extension/size validation (max 25 MB), EXIF orientation normalization, RGB conversion, 256×256 bilinear resizing, `[0, 1]` scaling for Autoencoder (`unit`), and ImageNet `(mean, std)` normalization for PatchCore (`imagenet`). Ground-truth masks use nearest-neighbor resizing.

---

## 18. Data Augmentation
`CategoryAwareAugmentor` (`src/data/augmentation.py`) applies geometry- and texture-preserving transforms strictly to the training dataloader (`train` split only), disabling orientation-breaking flips/rotations on categories such as `transistor`, `pill`, `cable`, `grid`, and `wood`.

---

## 19. Autoencoder Architecture
`ConvolutionalAutoencoder` (`src/models/autoencoder.py`) uses a 5-stage encoder (`3→c→2c→4c→8c→z`, defaulting to `c=32, z=128` at `256×256` -> `8×8`, and configured as `c=24, z=96` at `128×128` -> `4×4` for CPU-compatible local training) and symmetric bilinear-upsampling + 3×3 convolution decoder ending in `Sigmoid()`. Loss is `0.7·MSE + 0.3·L1`. Pixel error maps are Gaussian-smoothed (`σ=4.0`) and scored via top-1% pixel error.

---

## 20. PatchCore Architecture
`MultiScaleFeatureExtractor` (`src/models/feature_extractor.py`) extracts frozen `ResNet18` `layer2` (128-D) and `layer3` (256-D) activations, applies 3×3 local average pooling, aligns spatial grids (`32×32`), concatenates to 384-D, and L2-normalizes. `PatchCoreDetector` (`src/models/patchcore.py`) runs greedy k-center coreset subsampling and scores test patches via Euclidean nearest-neighbor distance (FAISS if installed; exact chunked `torch.cdist` fallback).

---

## 21. Implementation Details
- **Checkpointing & Resume:** Autoencoder saves `best_model.pt` and `last_checkpoint.pt` with early stopping (`patience=8`) and `--resume` support.
- **Persistence:** `InspectionDatabase` (`src/database/database.py`) uses parameterized SQLite queries; `generate_inspection_pdf` (`src/database/report_generator.py`) creates downloadable PDF inspection reports with embedded visualizations.

---

## 22. Experimental Setup
- **Category Evaluated:** `bottle`
- **Autoencoder Setup:** Epochs completed: 20 / 20, Best validation loss: 0.012316, Calibrated threshold: 0.056544
- **PatchCore Setup:** Backbone: resnet18, Memory bank patches: 4000, Search backend: torch_cdist, Calibrated threshold: 0.382371

---

## 23. Evaluation Metrics
- **Image-Level:** ROC-AUC, PR-AUC, Precision, Recall, F1-Score, Confusion Matrix (`tn, fp, fn, tp`).
- **Pixel-Level:** Pixel AUROC computed over test images with valid ground-truth masks (and all-zero masks for `test/good`).
- **Operational:** Mean inference latency (`ms/img`) and artifact disk footprint (`MB`).

---

## 24. Results and Analysis
| Model | Image ROC-AUC | PR-AUC | Precision | Recall | F1-Score | Pixel AUROC | Mean Latency (ms) | Artifact Size (MB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Autoencoder | 0.8349 | 0.9525 | 1.0000 | 0.6190 | 0.7647 | 0.7802 | 95.74 | 32.604 |
| PatchCore | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9808 | 254.44 | 5.862 |

Generated diagnostic plots (stored under `artifacts/experiment_results/bottle/` and `artifacts/autoencoder/bottle/`):
- `roc_comparison.png` — ROC curve comparing Autoencoder vs. PatchCore.
- `heatmap_comparison.png` — Side-by-side normal and defective test heatmaps vs. ground truth masks.
- `training_loss_curve.png` — Autoencoder training and validation loss convergence.

---

## 25. Model Comparison
In unsupervised surface inspection, **PatchCore** leverages rich pretrained multi-scale convolutional patch descriptors and exact nearest-neighbor matching, providing sharp local defect sensitivity without gradient training epochs. The **Convolutional Autoencoder** learns global normal appearance reconstruction from scratch, making it lightweight at inference (`best_model.pt`) and visually interpretable via reconstructed images, though susceptible to partially reconstructing small or subtle defects.

---

## 26. Application Screenshots & Artifacts
The 8-page Streamlit application (`streamlit run app/main.py`) provides: Overview Dashboard, Image Inspection, Anomaly Visualization, Model Comparison, Performance Analytics, Inspection History, Dataset Explorer, and About the Project. Real generated visual artifacts and UI verification details are logged in `DEVELOPMENT_LOG.md` and `FINAL_PROJECT_STATUS.md`.

---

## 27. Testing
Automated verification is implemented in `tests/` using Pytest covering: environment configuration, MVTec directory parsing and corruption detection, anti-leakage checks, image preprocessing/validation, category-aware augmentation, Autoencoder/PatchCore shapes and checkpoint save/reload, anomaly map rendering, evaluation metrics, SQLite CRUD/CSV export, PDF generation, Streamlit app & page module verification (plus live HTTP healthcheck and browser verification across all 8 pages), and invalid/corrupted/unsupported/missing-weights edge cases.

---

## 28. Limitations
1. Autoencoder reconstruction can over-generalize onto minor scratches or low-contrast stains.
2. Pretrained CNN features assume consistent camera viewpoint and illumination.
3. Single-category local CPU training takes longer for high epoch counts across all 15 categories; Google Colab GPU notebooks are provided for full-dataset scaling.
4. Academic benchmark results on MVTec AD do not certify industrial or safety-critical production reliability without on-site trials.

---

## 29. Future Scope
- Multi-category batch evaluation across all 15 MVTec AD classes via Colab GPU.
- Optional `WideResNet50-2` backbone and PRO-score region overlap evaluation.
- Containerized FastAPI + edge camera RTSP integration.

---

## 30. Conclusion
**INDUSTRIAL AI VISION** successfully delivers an end-to-end, verified unsupervised surface defect detection and localization system. By pairing a PyTorch Convolutional Autoencoder with a genuine PatchCore-style ResNet18 memory bank under strict leakage-free validation calibration—and connecting both to a professional dark-mode Streamlit inspection dashboard with SQLite logging and PDF/CSV reporting—the project provides both rigorous academic experimentation and a working local demonstration platform.

---

## 31. References
1. Bergmann, P., Fauser, M., Sattlegger, D., & Steger, C. (2019). *MVTec AD — A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection.* IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 9592–9600.
2. Roth, K., Pemula, L., Zepeda, J., Schölkopf, B., Brox, T., & Gehler, P. (2022). *Towards Total Recall in Industrial Anomaly Detection (PatchCore).* IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 14318–14328.
3. He, K., Zhang, X., Ren, S., & Sun, J. (2016). *Deep Residual Learning for Image Recognition.* IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 770–778.
4. Bergmann, P., Löwe, S., Fauser, M., Sattlegger, D., & Steger, C. (2019). *Improving Unsupervised Defect Segmentation by Applying Structural Similarity to Autoencoders.* VISIGRAPP (VISAPP), pp. 372–380.
