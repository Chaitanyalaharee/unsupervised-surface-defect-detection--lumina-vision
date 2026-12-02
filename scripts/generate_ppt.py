"""Generate the 18-slide academic PowerPoint presentation using actual project results and plots."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List, Optional

PROJECT_ROOT_PATH = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT_PATH) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_PATH))

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from src.utils.config import (
    AUTOENCODER_ARTIFACTS_DIR,
    EXPERIMENT_RESULTS_DIR,
    PROJECT_ROOT,
    REPORTS_DIR,
)

BG_DARK = RGBColor(11, 17, 32)
CARD_BG = RGBColor(15, 23, 42)
ACCENT_CYAN = RGBColor(56, 189, 248)
TEXT_WHITE = RGBColor(241, 245, 249)
TEXT_MUTED = RGBColor(148, 163, 184)


def _style_slide_bg(slide) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG_DARK


def _add_title_body_slide(
    prs: Presentation,
    title: str,
    bullets: List[str],
    subtitle: Optional[str] = None,
) -> object:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _style_slide_bg(slide)

    tb_title = slide.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12.0), Inches(0.8))
    p = tb_title.text_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = ACCENT_CYAN

    y_start = 1.25
    if subtitle:
        tb_sub = slide.shapes.add_textbox(Inches(0.6), Inches(1.1), Inches(12.0), Inches(0.45))
        ps = tb_sub.text_frame.paragraphs[0]
        ps.text = subtitle
        ps.font.size = Pt(14)
        ps.font.color.rgb = TEXT_MUTED
        y_start = 1.65

    tb_body = slide.shapes.add_textbox(Inches(0.75), Inches(y_start), Inches(11.8), Inches(5.3))
    tf = tb_body.text_frame
    tf.word_wrap = True
    for idx, line in enumerate(bullets):
        para = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        para.text = f"- {line}"
        para.font.size = Pt(17)
        para.font.color.rgb = TEXT_WHITE
        para.space_after = Pt(10)
    return slide


def build_presentation(
    category: str = "bottle",
    output_path: Optional[Path] = None,
) -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Slide 1: Title
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    _style_slide_bg(s1)
    t_box = s1.shapes.add_textbox(Inches(0.9), Inches(1.8), Inches(11.5), Inches(2.2))
    tf = t_box.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.text = "INDUSTRIAL AI VISION"
    p0.font.size = Pt(42)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT_CYAN
    p1 = tf.add_paragraph()
    p1.text = "AI-Based Unsupervised Industrial Surface Defect Detection and Localization System Using Deep Learning"
    p1.font.size = Pt(22)
    p1.font.color.rgb = TEXT_WHITE
    p1.space_before = Pt(14)
    p2 = tf.add_paragraph()
    p2.text = "Intelligent Visual Inspection. Smarter Manufacturing. | Benchmark: MVTec AD"
    p2.font.size = Pt(15)
    p2.font.color.rgb = TEXT_MUTED
    p2.space_before = Pt(18)

    # Slides 2-13
    _add_title_body_slide(
        prs,
        "2. Introduction",
        [
            "Automated Optical Inspection (AOI) is vital for modern smart manufacturing quality assurance.",
            "Manual visual inspection struggles with high production throughput, fatigue, and subjective criteria.",
            "Supervised deep learning requires abundant labeled defects—rare and unpredictable in real factories.",
            "Unsupervised anomaly detection learns exclusively from normal (defect-free) product images.",
        ],
    )
    _add_title_body_slide(
        prs,
        "3. Problem Statement",
        [
            "Detect diverse surface defects: scratches, cracks, holes, contamination, deformation, and discoloration.",
            "Classify unseen industrial products as NORMAL or POTENTIAL DEFECT without defect training labels.",
            "Localize suspicious defect regions spatially with interpretable anomaly heatmaps.",
            "Compare reconstruction-based (Autoencoder) vs. feature memory-bank (PatchCore) paradigms.",
        ],
    )
    _add_title_body_slide(
        prs,
        "4. Motivation",
        [
            "Zero-defect manufacturing demands consistent, tireless 24/7 surface quality checks.",
            "Normal product samples are plentiful; defective samples are scarce and open-set.",
            "Transparent anomaly heatmaps help quality engineers verify why a part was flagged.",
            "Validation-only threshold calibration ensures realistic, leakage-free industrial evaluation.",
        ],
    )
    _add_title_body_slide(
        prs,
        "5. Objectives",
        [
            "Build a modular MVTec AD dataset loader with integrity checks and anti-leakage verification.",
            "Implement deterministic preprocessing and category-aware training augmentation.",
            "Train and save a PyTorch Convolutional Autoencoder on normal images only.",
            "Build a PatchCore-style ResNet18 multi-scale feature memory bank with coreset subsampling.",
            "Evaluate both models quantitatively (ROC-AUC, Precision, Recall, F1, Pixel AUROC, Latency).",
            "Deliver an 8-page Streamlit dashboard backed by SQLite history and downloadable PDF/CSV reports.",
        ],
    )
    _add_title_body_slide(
        prs,
        "6. Existing System & Challenges",
        [
            "Manual human inspection: slow, costly, fatigue-prone, non-reproducible.",
            "Rule-based classical CV (Sobel/thresholding): brittle under lighting, reflection, and texture variation.",
            "Supervised classifiers: cannot detect novel/unseen defect classes absent during training.",
        ],
    )
    _add_title_body_slide(
        prs,
        "7. Proposed System",
        [
            "End-to-end unsupervised visual inspection platform: INDUSTRIAL AI VISION.",
            "Dual-model architecture comparing Convolutional Autoencoder and PatchCore side by side.",
            "Strict train/val split inside train/good; test split isolated strictly for final evaluation.",
            "Interactive dark-mode industrial dashboard with live inference, SQLite audit logs, and PDF reports.",
        ],
    )
    _add_title_body_slide(
        prs,
        "8. Dataset: MVTec Anomaly Detection (MVTec AD)",
        [
            "15 industrial categories: 10 Object (bottle, cable, capsule, hazelnut, metal_nut, pill, screw, toothbrush, transistor, zipper) + 5 Texture (carpet, grid, leather, tile, wood).",
            "Train split contains strictly defect-free ('good') images.",
            "Test split contains normal ('good') and multiple defect subclasses with pixel-level ground-truth masks.",
            "Starter benchmark verified on 'bottle' category; extensible to all 15 categories via configuration.",
        ],
    )
    _add_title_body_slide(
        prs,
        "9. System Architecture",
        [
            "Data Layer (src/data/): MVTecDatasetManager, ImagePreprocessor, CategoryAwareAugmentor.",
            "Model Layer (src/models/): ConvolutionalAutoencoder, MultiScaleFeatureExtractor, PatchCoreDetector.",
            "Training & Calibration (src/training/): Normal-only loops, checkpointing, validation threshold calibration.",
            "Inference & Evaluation (src/inference/, src/evaluation/): AnomalyPredictor, heatmaps, ROC/Pixel AUROC.",
            "Persistence & UI (src/database/, app/): SQLite InspectionDatabase, fpdf2 PDF reports, 8-page Streamlit app.",
        ],
    )
    _add_title_body_slide(
        prs,
        "10. Image Preprocessing & Category-Aware Augmentation",
        [
            "Validation & Safety: Extension check, 25 MB limit, PIL verify(), EXIF transpose, RGB conversion.",
            "Deterministic 256x256 bilinear resize; unit [0, 1] scaling for Autoencoder; ImageNet mean/std for PatchCore.",
            "Category-Aware Training Augmentation: Preserves defect semantics (e.g., flips disabled on transistor/pill).",
            "Validation and test splits remain completely unaugmented.",
        ],
    )
    _add_title_body_slide(
        prs,
        "11. Model A: Convolutional Autoencoder",
        [
            "5-stage symmetric encoder-decoder (3 -> 32 -> 64 -> 128 -> 256 -> 128 spatial bottleneck).",
            "Bilinear upsampling + 3x3 Conv2d avoids transposed-convolution checkerboard artifacts.",
            "Trained with 0.7 * MSE + 0.3 * L1 loss, AdamW, ReduceLROnPlateau, and early stopping.",
            "Pixel-wise reconstruction error smoothed (sigma=4.0) and scored via top-1% pixel error.",
        ],
    )
    _add_title_body_slide(
        prs,
        "12. Model B: PatchCore-Style Feature Memory Bank",
        [
            "Frozen ImageNet-pretrained ResNet18 extracting multi-scale layer2 (128-D) + layer3 (256-D) features.",
            "3x3 local neighborhood pooling + L2 normalization yielding 384-D patch embeddings.",
            "Greedy k-center coreset subsampling retains representative normal patches in compact memory bank.",
            "Exact L2 nearest-neighbor search (FAISS if available; chunked torch.cdist fallback) upsampled to 256x256.",
        ],
    )
    _add_title_body_slide(
        prs,
        "13. Application Demonstration (Streamlit Dashboard)",
        [
            "Page 1-2: Overview Dashboard (live SQLite KPIs) & Image Inspection (upload/sample, NORMAL vs POTENTIAL DEFECT).",
            "Page 3: Anomaly Visualization (interactive Plotly intensity map + bounding boxes of suspicious regions).",
            "Page 4-5: Model Comparison & Performance Analytics (ROC, PR curves, confusion matrices, loss curves).",
            "Page 6-8: Inspection History (search/filter/CSV), Dataset Explorer, and About the Project.",
        ],
    )

    # Slide 14: Experimental Results (Actual figures & metrics)
    eval_path = EXPERIMENT_RESULTS_DIR / category / "evaluation_summary.json"
    roc_plot = EXPERIMENT_RESULTS_DIR / category / "roc_comparison.png"
    heat_plot = EXPERIMENT_RESULTS_DIR / category / "heatmap_comparison.png"
    loss_plot = AUTOENCODER_ARTIFACTS_DIR / category / "training_loss_curve.png"

    s14 = _add_title_body_slide(
        prs,
        f"14. Experimental Results ({category.capitalize()} Category)",
        [
            "All metrics below were computed on the held-out MVTec AD test split using validation-only thresholds."
            if eval_path.is_file()
            else "Run evaluation to populate experimental figures for this category."
        ],
    )
    x_img = 0.7
    for img_p in (roc_plot, heat_plot, loss_plot):
        if img_p.is_file():
            s14.shapes.add_picture(str(img_p), Inches(x_img), Inches(2.4), width=Inches(3.9))
            x_img += 4.1

    # Slide 15: Model Comparison (Actual numbers)
    comp_bullets: List[str] = []
    if eval_path.is_file():
        summary = json.loads(eval_path.read_text(encoding="utf-8"))
        for m_name in ("Autoencoder", "PatchCore"):
            m = summary.get("models", {}).get(m_name)
            if m:
                im = m["image_metrics"]
                roc_s = f"{im['roc_auc']:.4f}" if im["roc_auc"] is not None else "N/A"
                pix_s = f"{m['pixel_auroc']:.4f}" if m.get("pixel_auroc") is not None else "N/A"
                comp_bullets.append(
                    f"{m_name}: Image ROC-AUC={roc_s} | Precision={im['precision']:.4f} | "
                    f"Recall={im['recall']:.4f} | F1={im['f1_score']:.4f} | Pixel AUROC={pix_s} | "
                    f"Latency={m['mean_inference_ms']:.2f} ms/img"
                )
    if not comp_bullets:
        comp_bullets = ["Evaluation summary not generated yet; run src.evaluation.comparison."]
    _add_title_body_slide(prs, f"15. Model Comparison ({category.capitalize()})", comp_bullets)

    _add_title_body_slide(
        prs,
        "16. Advantages and Limitations",
        [
            "Advantages: Normal-only training, zero defect-label requirement, localized heatmaps, reproducible validation thresholds.",
            "Autoencoder Limitation: Can over-generalize and partially reconstruct small/low-contrast defects.",
            "PatchCore Limitation: Memory footprint scales with training patch diversity; sensitive to large lighting domain shifts.",
            "Scope Note: Academic benchmark performance does not replace factory-floor qualification trials.",
        ],
    )
    _add_title_body_slide(
        prs,
        "17. Future Scope",
        [
            "Scale multi-category training across all 15 MVTec AD classes using Google Colab GPU.",
            "Add WideResNet50-2 backbone option and PRO-score pixel segmentation evaluation.",
            "Deploy as a containerized FastAPI microservice connected to industrial camera streams.",
        ],
    )
    _add_title_body_slide(
        prs,
        "18. Conclusion",
        [
            "Delivered INDUSTRIAL AI VISION: an end-to-end unsupervised defect detection and localization system.",
            "Verified dataset management, category-aware preprocessing, PyTorch Autoencoder, and PatchCore pipelines.",
            "Demonstrated real quantitative comparison, SQLite inspection tracking, and automated PDF/CSV reporting.",
        ],
    )

    out = output_path or (REPORTS_DIR / f"INDUSTRIAL_AI_VISION_Presentation_{category}.pptx")
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    return out


if __name__ == "__main__":
    saved = build_presentation("bottle")
    print("Generated PPTX:", saved)
