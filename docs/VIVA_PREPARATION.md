# VIVA PREPARATION GUIDE — INDUSTRIAL AI VISION

**Project Title:** AI-Based Unsupervised Industrial Surface Defect Detection and Localization System Using Deep Learning  
**Dataset:** MVTec Anomaly Detection (MVTec AD)  
**Models:** Convolutional Autoencoder (PyTorch) & PatchCore-Style Memory Bank (ResNet18)

---

## 1. Two-Minute Project Explanation (Elevator Pitch)

> "Our project, **INDUSTRIAL AI VISION**, is an unsupervised visual quality-control system for manufacturing lines. In real factories, normal products are abundant, whereas defects like scratches, cracks, contamination, and deformations are rare and unpredictable. Collecting and labeling every possible defect type for supervised classification is impractical.  
> To solve this, our system trains **exclusively on normal (defect-free) images** from the MVTec AD benchmark. We implemented and compared two distinct unsupervised deep learning paradigms:  
> 1. A **Convolutional Autoencoder** built in PyTorch that learns to reconstruct normal appearance and detects anomalies via pixel-wise reconstruction error.  
> 2. A **PatchCore-style feature memory-bank detector** using frozen multi-scale `ResNet18` embeddings (`layer2` and `layer3`), greedy k-center coreset subsampling, and nearest-neighbor distance scoring.  
> Decision thresholds are calibrated strictly on held-out normal validation images—never touching test labels—and the trained models power a multi-page Streamlit dashboard with spatial anomaly heatmaps, SQLite inspection history, and downloadable PDF inspection reports."

---

## 2. Five-Minute Detailed Explanation (Architecture + Flow)

1. **Problem & Motivation:** Manual inspection suffers from fatigue and inconsistency. Supervised CNN classifiers fail when unseen defect types appear. Unsupervised anomaly detection learns the manifold of normality instead.
2. **Dataset & Anti-Leakage Pipeline:** Using MVTec AD (`bottle` starter category, extensible to all 15 object and texture categories), our `MVTecDatasetManager` verifies file integrity, detects corrupted files, reads ground-truth pixel masks, and enforces deterministic `train`/`val` splits strictly inside `train/good` with path and hash leakage checks.
3. **Preprocessing & Category-Aware Augmentation:** Images are resized to 256×256 RGB. Autoencoders normalize to `[0, 1]` (`unit`), while PatchCore uses ImageNet mean/std normalization. Training augmentations follow category-specific policies (e.g., rotational/flip transforms allowed for `bottle`, disabled for `transistor` or `pill` where orientation/text semantics matter).
4. **Model A — Convolutional Autoencoder:** 5-stage encoder (`3→32→64→128→256→128`) downsamples `256×256` to `8×8` spatial latent bottleneck; symmetric bilinear-upsampling decoder avoids transposed-conv checkerboard artifacts and optimizes `0.7·MSE + 0.3·L1` loss. Pixel error maps are Gaussian-smoothed (`σ=4.0`) and aggregated via top-1% pixel error.
5. **Model B — PatchCore-Style Detector:** Extracts locally pooled `ResNet18` `layer2` (128-D) + `layer3` (256-D) embeddings (384-D normalized vectors on a `32×32` patch grid), selects a diverse coreset via greedy k-center projection, and scores test patches via Euclidean nearest-neighbor distance (FAISS if available, exact chunked `torch.cdist` fallback).
6. **Evaluation & Deployment:** Both models are compared on identical test splits using Image ROC-AUC, PR-AUC, Precision, Recall, F1, Confusion Matrix, Pixel AUROC, and inference latency. The Streamlit dashboard connects directly to saved model weights, logs inspections in SQLite, and exports CSV/PDF reports.

---

## 3. How to Defend Key Model & Engineering Choices

- **Why Unsupervised instead of Supervised Classification?** Industrial defects are open-set (new defect types appear on the line), and defective samples are scarce.
- **Why compare Autoencoder vs. PatchCore?** Autoencoders represent classical generative/reconstruction baselines, whereas PatchCore represents modern pretrained feature-matching. Comparing them empirically demonstrates why mid-level pretrained CNN patch features outperform pixel reconstruction on subtle surface anomalies.
- **Why ResNet18 instead of WideResNet50-2?** ResNet18 (`384`-D combined `layer2+layer3`) balances strong discriminative texture/object representations with fast CPU inference and modest memory footprint, while our `MultiScaleFeatureExtractor` supports `wide_resnet50_2` via configuration.
- **Why bilinear upsampling + Conv2d instead of ConvTranspose2d?** Standard transposed convolutions often produce checkerboard grid artifacts in reconstructed images that artificially inflate reconstruction error; bilinear upsampling followed by 3×3 convolution produces smoother reconstructions.
- **Why calibrate thresholds on normal validation data?** Tuning thresholds on test labels leaks test information and invalidates benchmark integrity. Using `max(mean + 3·std, p99)` on held-out normal validation images mirrors real factory deployment where only normal samples are available before launch.

---

## 4. 60+ Viva Questions & Answers

### Section A: Computer Vision & Deep Learning Foundations

**Q1. What is Computer Vision?**  
- *Short:* A field of AI enabling machines to interpret and extract structured meaning from digital images and videos.  
- *Detailed:* It combines image processing, geometry, and deep neural networks to automate tasks like inspection, localization, and segmentation.  
- *Example:* Detecting a hairline crack on a glass bottle rim on a conveyor belt.

**Q2. Why use Deep Learning instead of classical edge/threshold filters for defect detection?**  
- *Short:* Classical filters break under lighting changes, reflections, and complex textures; deep features generalize better across normal variation.  
- *Detailed:* Handcrafted Sobel/Canny thresholds flag specular highlights or normal surface grain as defects, whereas learned representations capture higher-level semantic consistency.

**Q3. What is a Convolutional Neural Network (CNN)?**  
- *Short:* A neural network using learnable spatial convolution kernels to extract local patterns hierarchically.  
- *Detailed:* Early layers detect edges and color gradients, middle layers capture textures and parts, and deeper layers encode semantic structures while preserving translation equivariance.

**Q4. What is the role of an activation function like LeakyReLU or ReLU?**  
- *Short:* Introduces non-linearity so stacked layers can model complex functions beyond linear transformations.  
- *Detailed:* In our Autoencoder, `LeakyReLU(0.2)` avoids "dying ReLU" zero-gradient regions during reconstruction training.

**Q5. What is Batch Normalization and why is it used?**  
- *Short:* Normalizes layer activations per mini-batch to stabilize and speed up training.  
- *Detailed:* Reduces internal covariate shift, acts as mild regularization, and enables higher stable learning rates in deep convolutional blocks.

**Q6. What is the difference between supervised, unsupervised, and self-supervised learning?**  
- *Short:* Supervised uses labeled pairs `(X, y)`; unsupervised learns structure from unlabeled `X` (normal-only here); self-supervised creates pretext tasks from `X`.  
- *Detailed:* Our system is unsupervised anomaly detection because training uses only unlabeled normal (`good`) products without defect annotations.

**Q7. Why is normal-only training ideal for industrial inspection?**  
- *Short:* Factories produce millions of normal parts and very few defective ones, and novel defect types cannot be anticipated in advance.  
- *Detailed:* Training on normal-only samples turns defect detection into out-of-distribution/anomaly detection rather than closed-set classification.

**Q8. What is transfer learning in computer vision?**  
- *Short:* Reusing weights pretrained on a large dataset (e.g., ImageNet) for a downstream task.  
- *Detailed:* PatchCore leverages ImageNet-pretrained `ResNet18` filters that already respond to edges, textures, and geometric anomalies without needing industrial retraining.

**Q9. What is overfitting and how do we prevent it?**  
- *Short:* When a model memorizes training examples and performs poorly on unseen data.  
- *Detailed:* We mitigate overfitting via held-out validation loss monitoring, early stopping (`patience`), AdamW weight decay, and category-safe data augmentation.

**Q10. What is the difference between object and texture categories in MVTec AD?**  
- *Short:* Object categories (e.g., `bottle`, `transistor`) have structured part layouts; texture categories (e.g., `carpet`, `wood`) have repeating surface patterns.  
- *Detailed:* MVTec AD contains 10 object and 5 texture categories, testing whether a detector handles both structural defects and fine surface irregularities.

---

### Section B: Convolutional Autoencoder

**Q11. What is an Autoencoder?**  
- *Short:* A neural network trained to compress input data into a latent representation and reconstruct the original input from it.  
- *Detailed:* By constraining capacity at the bottleneck, the autoencoder learns dominant normal patterns rather than identity copying.

**Q12. What are the roles of the Encoder, Latent Space, and Decoder?**  
- *Short:* Encoder compresses `(3, 256, 256)` to `(128, 8, 8)`; latent space stores compressed features; decoder reconstructs `(3, 256, 256)`.  
- *Detailed:* Spatial downsampling forces abstraction of normal geometry and appearance; the decoder maps that latent representation back to pixel space.

**Q13. Why must the Autoencoder output dimensions match the input dimensions?**  
- *Short:* Because anomaly maps are computed by pixel-by-pixel comparison `(x - x_hat)`.  
- *Detailed:* Our decoder ends with `Sigmoid()` and a safeguard spatial interpolation if needed so output shape strictly equals `(B, 3, H, W)` in `[0, 1]`.

**Q14. What reconstruction loss function does our Autoencoder use?**  
- *Short:* Combined MSE and L1 loss: `L = 0.7 * MSE(x, x_hat) + 0.3 * L1(x, x_hat)`.  
- *Detailed:* MSE penalizes large structural outliers strongly, while L1 preserves sharper edges and resists over-smoothing.  
- *Formula:* `MSE = (1/N) * sum((x_i - x_hat_i)^2)`, `L1 = (1/N) * sum(|x_i - x_hat_i|)`.

**Q15. Why use Sigmoid at the final decoder layer?**  
- *Short:* Bounds predicted pixel intensities to `[0, 1]`, matching unit-normalized input images.  
- *Detailed:* Prevents unbounded output drift and stabilizes reconstruction error ranges.

**Q16. How does an Autoencoder generate an anomaly heatmap?**  
- *Short:* Computes per-pixel error averaged across RGB channels, followed by Gaussian smoothing.  
- *Detailed:* `error(h, w) = 0.7 * mean_c((x - x_hat)^2) + 0.3 * mean_c(|x - x_hat|)`; smoothed with `σ=4.0` to suppress pixel noise.

**Q17. Why do we use top-1% pixel error instead of mean image error for the image-level score?**  
- *Short:* Small localized defects occupy <2% of pixels and get diluted by averaging over the whole image.  
- *Detailed:* Taking the mean of the top 1% highest-error pixels preserves sensitivity to small scratches/cracks while avoiding single-pixel noise spikes.

**Q18. What is a major limitation of reconstruction-based Autoencoders?**  
- *Short:* Over-generalization: the autoencoder may partially reconstruct small or low-contrast defects, reducing anomaly score contrast.  
- *Detailed:* Also, pixel-wise MSE ignores perceptual/semantic differences—small shifts in alignment or lighting can cause large pixel MSE even on normal parts.

**Q19. What is Early Stopping and why did we implement it?**  
- *Short:* Halts training when validation loss stops improving for `patience` epochs.  
- *Detailed:* Prevents wasting compute and prevents the autoencoder from memorizing minor normal noise; we restore `best_model.pt`.

**Q20. Why use AdamW and ReduceLROnPlateau?**  
- *Short:* AdamW decouples weight decay from adaptive gradients; ReduceLROnPlateau halves learning rate when validation loss plateaus.  
- *Detailed:* Produces smoother convergence into low-reconstruction-error minima on small industrial datasets (~200 images/category).

---

### Section C: PatchCore-Style Anomaly Detection

**Q21. What is PatchCore?**  
- *Short:* A state-of-the-art unsupervised anomaly detection method using a memory bank of locally aware pretrained CNN patch features.  
- *Detailed:* Instead of reconstructing pixels, PatchCore stores representative normal patch embeddings and scores test patches by nearest-neighbor distance.

**Q22. Why does PatchCore NOT require iterative gradient training (epochs)?**  
- *Short:* It uses a frozen ImageNet-pretrained backbone (`ResNet18`) and constructs a non-parametric memory bank in one pass over `train/good`.  
- *Detailed:* Feature extraction + coreset subsampling takes seconds to minutes rather than dozens of backpropagation epochs.

**Q23. Which ResNet18 layers do we extract features from and why?**  
- *Short:* Intermediate layers `layer2` (128 channels) and `layer3` (256 channels), concatenated into 384-D patch vectors.  
- *Detailed:* `layer1` is too low-level/noisy, while `layer4` is too ImageNet-class-specific and low spatial resolution. Mid-level layers balance spatial detail and semantic awareness.

**Q24. How are multi-scale feature maps aligned?**  
- *Short:* `layer3` (16×16) is bilinearly upsampled to match `layer2` spatial resolution (32×32 for 256×256 input) and concatenated along channels.  
- *Detailed:* Each `(h, w)` cell becomes a multi-scale descriptor capturing both fine texture and broader neighborhood context.

**Q25. Why apply local neighborhood average pooling (`AvgPool2d(3x3)`) before concatenating?**  
- *Short:* Makes each patch embedding locally aware of its 3×3 spatial neighborhood, increasing robustness to small shifts.

**Q26. Why L2-normalize patch feature vectors?**  
- *Short:* Places embeddings on a unit hypersphere so Euclidean distance directly reflects directional/cosine dissimilarity without norm bias.

**Q27. What is Coreset Subsampling and why is it needed?**  
- *Short:* Selects a compact, diverse subset of normal patch vectors so memory and search latency stay small without losing coverage.  
- *Detailed:* Storing every patch of 209 bottle images (`209 × 1024 ≈ 214k` patches) slows nearest-neighbor search; greedy k-center coreset sampling retains diverse boundary patches at ~10–15% size.

**Q28. How does greedy k-center coreset selection work?**  
- *Short:* Iteratively picks the patch farthest from all already-selected patches in projected feature space.  
- *Detailed:* Maximizes coverage of the normal feature manifold rather than clustering densely around repetitive background patches.

**Q29. How does nearest-neighbor scoring detect defects?**  
- *Short:* Computes L2 distance `d(p, m*) = min_{m in MemoryBank} ||p - m||_2` for each test patch `p`.  
- *Detailed:* Normal patches match closely (`d` small); anomalous patches lie outside the normal manifold (`d` large).

**Q30. Why use FAISS, and what is our fallback on Windows?**  
- *Short:* FAISS accelerates high-dimensional L2 nearest-neighbor search; when unavailable, we fall back to exact chunked `torch.cdist`.  
- *Detailed:* Both compute exact Euclidean distances, ensuring zero accuracy degradation when FAISS is absent.

**Q31. How is the PatchCore spatial anomaly map constructed at full image resolution?**  
- *Short:* Patch distances form a `(H_f, W_f)` grid (e.g., 32×32), which is bilinearly upsampled to `(256, 256)` and Gaussian-smoothed (`σ=4.0`).

**Q32. Why does PatchCore typically outperform a basic Autoencoder on MVTec AD?**  
- *Short:* Pretrained CNN features encode rich structural and textural semantics that remain discriminative even for tiny scratches or subtle color defects.

**Q33. What are PatchCore's limitations?**  
- *Short:* Higher memory usage as category/dataset size grows, reliance on ImageNet feature priors, and slower inference if memory bank is huge without compression.

---

### Section D: Preprocessing, Augmentation & Data Integrity

**Q34. What is Image Normalization and why do our two models use different normalizations?**  
- *Short:* Autoencoder uses `[0, 1]` (`unit`) to match `Sigmoid()` reconstruction; PatchCore uses ImageNet `(mean, std)` to match pretrained `ResNet18` weights.

**Q35. Why must validation and test images remain unaugmented?**  
- *Short:* Augmenting test/validation images alters geometry and breaks reproducible, unbiased evaluation.

**Q36. Why is data augmentation category-aware in this project?**  
- *Short:* Geometric transforms like flips can turn a valid object into an invalid orientation (e.g., flipping a `transistor` or text-stamped `pill` breaks semantics).  
- *Detailed:* `CATEGORY_AUGMENTATION_POLICY` encodes safe flags per category with documented rationales.

**Q37. What is data leakage and how do we prevent it?**  
- *Short:* Using test data information during training or threshold tuning, causing overly optimistic scores.  
- *Detailed:* `MVTecDatasetManager.verify_no_data_leakage()` checks zero path overlap, zero SHA-256 hash overlap, and zero defective samples in `train`/`val`.

**Q38. Why do we verify image integrity (`Image.verify()`) during dataset scanning?**  
- *Short:* Detects zero-byte or corrupted image files upfront so training loops don't crash mid-epoch.

**Q39. How are ground-truth masks stored and matched in MVTec AD?**  
- *Short:* Binary PNGs under `ground_truth/<defect_type>/<stem>_mask.png`; `test/good` has all-zero implicit masks.

**Q40. What interpolation mode is used when resizing masks vs. images?**  
- *Short:* Images use `BILINEAR` interpolation; binary segmentation masks use `NEAREST` to preserve crisp `{0, 1}` boundaries.

---

### Section E: Evaluation Metrics & Threshold Calibration

**Q41. What is a Confusion Matrix?**  
- *Short:* A 2×2 table of True Positives (TP), False Positives (FP), True Negatives (TN), and False Negatives (FN).  
- *Example:* In quality control, FN is a missed defective product shipped to a customer; FP is a good product falsely rejected.

**Q42. Define Precision, Recall, and F1-Score.**  
- *Formulas:* `Precision = TP / (TP + FP)`, `Recall = TP / (TP + FN)`, `F1 = 2 * Precision * Recall / (Precision + Recall)`.  
- *Context:* High Recall minimizes missed defects; high Precision minimizes unnecessary scrap/re-inspection.

**Q43. What is ROC-AUC (Image-Level)?**  
- *Short:* Area Under the Receiver Operating Characteristic curve (TPR vs. FPR across all possible thresholds).  
- *Detailed:* Threshold-independent measure (`0.5` = random, `1.0` = perfect ranking of defective images above normal ones).

**Q44. What is Precision-Recall AUC (PR-AUC)?**  
- *Short:* Area under Precision vs. Recall curve; especially informative when normal vs. defective counts are imbalanced.

**Q45. What is Pixel-Level AUROC?**  
- *Short:* Evaluates localization quality by treating every pixel in test images as a binary classification against ground-truth defect masks.  
- *Detailed:* Ensures the model highlights the *actual defect location* rather than getting lucky from background artifacts.

**Q46. Why is threshold selection critical, and how do we select it without cheating?**  
- *Short:* Anomaly scores are continuous; deployment requires a binary cutoff (`score > threshold`).  
- *Detailed:* We compute `threshold = max(mean + 3·std, 99th percentile)` strictly on held-out normal `val` scores—never peeking at test labels.

**Q47. Why might a model have high ROC-AUC (e.g., 0.95) yet lower F1-Score?**  
- *Short:* ROC-AUC measures ranking across all thresholds, while F1 depends on the single unsupervised validation threshold chosen without defective calibration samples.

**Q48. Why do we measure Inference Time (ms/image) and Artifact Size (MB)?**  
- *Short:* Factory conveyor lines have strict latency budgets (e.g., <100 ms/part) and edge devices have memory limits.

---

### Section F: Software Architecture, Database & Application

**Q49. Why separate `src/` (ML backend) from `app/` (Streamlit frontend)?**  
- *Short:* Separation of concerns allows CLI training, Colab execution, automated Pytest testing, and UI updates independently.

**Q50. Why use SQLite for inspection history?**  
- *Short:* Lightweight, serverless, ACID-compliant relational storage bundled with Python—ideal for single-node local industrial logging.

**Q51. How do we prevent SQL injection in `InspectionDatabase`?**  
- *Short:* All queries use parameterized `?` placeholders and whitelist-validated `ORDER BY` column names.

**Q52. How does the application protect against invalid or corrupted uploads?**  
- *Short:* `validate_and_load_image()` checks extension whitelist, 25 MB max size, minimum 16×16 resolution, and `PIL.Image.verify()` before passing data to PyTorch.

**Q53. How does the app behave if trained weights for a category aren't present?**  
- *Short:* Raises `ModelArtifactUnavailableError` and displays a clear user-friendly guidance message instead of crashing with a traceback.

**Q54. How are heatmap overlays computed so the underlying product remains visible?**  
- *Short:* Applies OpenCV `COLORMAP_JET` and blends with spatially adaptive alpha (`0.1` in normal regions up to `0.75` at peak hotspots).

**Q55. How are bounding boxes of suspicious regions extracted?**  
- *Short:* Thresholds the normalized `[0, 1]` map at `0.60`, finds external contours via `cv2.findContours`, filters tiny noise (`area < 25 px`), and sorts regions by peak intensity.

**Q56. What is stored in PDF inspection reports and how are they generated?**  
- *Short:* Generated via `fpdf2` containing Inspection ID, date, category, model, status, score, threshold, latency, visual panels, and technical explanation.

**Q57. How do we ensure reproducibility across runs?**  
- *Short:* `set_global_seed(42)` fixes Python, NumPy, and PyTorch random seeds and enables deterministic `train`/`val` splitting.

**Q58. How does Google Colab GPU training integrate with local laptop inference?**  
- *Short:* Notebooks train on Colab GPU and save compact artifacts (`best_model.pt` / `memory_bank.npy` + `metadata.json`); copying those folders into `artifacts/` enables immediate local CPU inference.

**Q59. What automated tests verify system reliability?**  
- *Short:* Pytest suite covering dataset scanning, corruption detection, anti-leakage, preprocessing, Autoencoder/PatchCore shapes & save/reload, metrics, SQLite CRUD, PDF export, Streamlit `AppTest` navigation, and invalid-input edge cases.

**Q60. Can benchmark accuracy on MVTec AD guarantee factory readiness?**  
- *Short:* No—MVTec AD is a controlled academic benchmark; real production deployment requires site-specific lighting trials, false-reject cost analysis, and ongoing drift monitoring.

**Q61. What cross-question might an examiner ask about comparing MSE vs SSIM?**  
- *Answer:* MSE compares raw pixel intensities independently; SSIM captures local luminance, contrast, and structural correlation. Our combined `0.7·MSE + 0.3·L1` is fast and stable, and adding SSIM loss is a natural future extension.

**Q62. What happens if a new defect is smaller than a PatchCore receptive patch?**  
- *Answer:* Very tiny sub-pixel defects may blend into surrounding normal features in `layer3`; increasing input resolution (e.g., 384×384) or incorporating `layer1` features improves micro-defect sensitivity at higher compute cost.
