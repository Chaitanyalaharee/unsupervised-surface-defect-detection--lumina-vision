"""Quantitative and qualitative comparison between Autoencoder and PatchCore models."""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_mpl_dir = Path(__file__).resolve().parents[2] / ".cache" / "matplotlib"
_mpl_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_mpl_dir))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

from src.data.dataset_loader import MVTecDatasetManager, SampleRecord
from src.data.preprocessing import ImagePreprocessor, MVTecTorchDataset
from src.evaluation.metrics import (
    compute_image_level_metrics,
    compute_per_defect_breakdown,
    compute_pixel_level_auroc,
)
from src.inference.anomaly_maps import (
    normalize_anomaly_map,
    overlay_heatmap_on_image,
    render_heatmap_rgb,
    smooth_anomaly_map,
)
from src.models.autoencoder import (
    AutoencoderConfig,
    ConvolutionalAutoencoder,
    compute_pixel_error_map,
)
from src.models.patchcore import PatchCoreDetector
from src.training.train_autoencoder import compute_autoencoder_image_scores
from src.utils.config import (
    AUTOENCODER_ARTIFACTS_DIR,
    DATASET_ROOT,
    EXPERIMENT_RESULTS_DIR,
    PATCHCORE_ARTIFACTS_DIR,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _dir_size_mb(path: Path) -> float:
    if not path.is_dir():
        return 0.0
    total = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    return round(total / (1024 * 1024), 3)


def evaluate_autoencoder_on_test(
    category: str,
    test_records: List[SampleRecord],
    autoencoder_dir: Path = AUTOENCODER_ARTIFACTS_DIR,
    device: Optional[torch.device] = None,
) -> Dict[str, Any]:
    """Evaluate saved Autoencoder on the category test split without touching test labels for tuning."""
    device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
    cat_dir = Path(autoencoder_dir) / category
    ckpt_path = cat_dir / "best_model.pt"
    meta_path = cat_dir / "metadata.json"
    if not ckpt_path.is_file() or not meta_path.is_file():
        raise FileNotFoundError(f"Autoencoder artifacts missing for '{category}' in {cat_dir}")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    config = AutoencoderConfig.from_dict(ckpt.get("config", meta.get("config", {})))
    model = ConvolutionalAutoencoder(config).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    preprocessor = ImagePreprocessor(image_size=config.image_size, normalization="unit")
    ds = MVTecTorchDataset(test_records, preprocessor=preprocessor, augmentor=None)
    loader = DataLoader(ds, batch_size=8, shuffle=False, num_workers=0)

    y_true: List[int] = []
    defect_types: List[str] = []
    gt_masks: List[np.ndarray] = []
    valid_mask_flags: List[bool] = []
    pred_maps: List[np.ndarray] = []
    recons_uint8: List[np.ndarray] = []
    originals_uint8: List[np.ndarray] = []
    scores_list: List[float] = []

    t0 = time.perf_counter()
    with torch.no_grad():
        batch_offset = 0
        for batch in loader:
            imgs = batch["image"].to(device)
            recon, _ = model(imgs)
            raw_maps = compute_pixel_error_map(imgs, recon).cpu().numpy()

            for i in range(imgs.shape[0]):
                rec = test_records[batch_offset + i]
                smoothed = smooth_anomaly_map(raw_maps[i], sigma=4.0)
                score = float(
                    compute_autoencoder_image_scores(
                        smoothed[None, ...], top_k_fraction=config.score_top_k_fraction
                    )[0]
                )
                pred_maps.append(smoothed)
                scores_list.append(score)
                y_true.append(int(rec.label))
                defect_types.append(rec.defect_type)
                gt_masks.append(batch["mask"][i].numpy())
                # Normal test images have an all-zero GT mask; defective images only count if GT mask exists.
                valid_mask_flags.append(rec.label == 0 or (rec.mask_path is not None and rec.mask_path.is_file()))
                originals_uint8.append(preprocessor.tensor_to_uint8(imgs[i]))
                recons_uint8.append(preprocessor.tensor_to_uint8(recon[i]))
            batch_offset += imgs.shape[0]
    total_ms = (time.perf_counter() - t0) * 1000.0

    threshold = float(meta["threshold"])
    img_metrics = compute_image_level_metrics(y_true, scores_list, threshold)
    pixel_auroc = compute_pixel_level_auroc(gt_masks, pred_maps, valid_mask_flags=valid_mask_flags)
    breakdown = compute_per_defect_breakdown(defect_types, y_true, scores_list, threshold)

    param_count = sum(p.numel() for p in model.parameters())
    return {
        "model": "Autoencoder",
        "category": category,
        "image_metrics": img_metrics,
        "pixel_auroc": pixel_auroc,
        "mean_inference_ms": round(total_ms / max(1, len(test_records)), 2),
        "artifact_size_mb": _dir_size_mb(cat_dir),
        "parameter_count": int(param_count),
        "defect_breakdown": breakdown,
        "calibration": meta.get("calibration", {}),
        "_samples": {
            "originals": originals_uint8,
            "recons": recons_uint8,
            "maps": pred_maps,
            "masks": gt_masks,
            "scores": scores_list,
            "labels": y_true,
            "defect_types": defect_types,
        },
    }


def evaluate_patchcore_on_test(
    category: str,
    test_records: List[SampleRecord],
    patchcore_dir: Path = PATCHCORE_ARTIFACTS_DIR,
    device: Optional[torch.device] = None,
) -> Dict[str, Any]:
    """Evaluate saved PatchCore memory bank on the category test split."""
    device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
    cat_dir = Path(patchcore_dir) / category
    meta_path = cat_dir / "metadata.json"
    if not (cat_dir / "memory_bank.npy").is_file() or not meta_path.is_file():
        raise FileNotFoundError(f"PatchCore artifacts missing for '{category}' in {cat_dir}")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    detector = PatchCoreDetector.load(cat_dir, device=device)
    preprocessor = ImagePreprocessor(image_size=detector.config.image_size, normalization="imagenet")
    ds = MVTecTorchDataset(test_records, preprocessor=preprocessor, augmentor=None)
    loader = DataLoader(ds, batch_size=8, shuffle=False, num_workers=0)

    y_true: List[int] = []
    defect_types: List[str] = []
    gt_masks: List[np.ndarray] = []
    valid_mask_flags: List[bool] = []
    pred_maps: List[np.ndarray] = []
    originals_uint8: List[np.ndarray] = []
    scores_list: List[float] = []

    t0 = time.perf_counter()
    batch_offset = 0
    for batch in loader:
        imgs = batch["image"]
        raw_maps, batch_scores = detector.predict_batch(imgs)
        for i in range(imgs.shape[0]):
            rec = test_records[batch_offset + i]
            smoothed = smooth_anomaly_map(raw_maps[i], sigma=4.0)
            pred_maps.append(smoothed)
            scores_list.append(float(batch_scores[i]))
            y_true.append(int(rec.label))
            defect_types.append(rec.defect_type)
            gt_masks.append(batch["mask"][i].numpy())
            valid_mask_flags.append(rec.label == 0 or (rec.mask_path is not None and rec.mask_path.is_file()))
            originals_uint8.append(preprocessor.tensor_to_uint8(imgs[i]))
        batch_offset += imgs.shape[0]
    total_ms = (time.perf_counter() - t0) * 1000.0

    threshold = float(meta["threshold"])
    img_metrics = compute_image_level_metrics(y_true, scores_list, threshold)
    pixel_auroc = compute_pixel_level_auroc(gt_masks, pred_maps, valid_mask_flags=valid_mask_flags)
    breakdown = compute_per_defect_breakdown(defect_types, y_true, scores_list, threshold)

    calibration = (
        meta.get("calibration")
        or meta.get("val_score_stats")
        or meta.get("metadata", {}).get("calibration")
        or {}
    )

    return {
        "model": "PatchCore",
        "category": category,
        "image_metrics": img_metrics,
        "pixel_auroc": pixel_auroc,
        "mean_inference_ms": round(total_ms / max(1, len(test_records)), 2),
        "artifact_size_mb": _dir_size_mb(cat_dir),
        "memory_bank_patches": int(detector.memory_bank.shape[0]) if detector.memory_bank is not None else 0,
        "search_backend": detector.search_backend,
        "defect_breakdown": breakdown,
        "calibration": calibration,
        "_samples": {
            "originals": originals_uint8,
            "maps": pred_maps,
            "masks": gt_masks,
            "scores": scores_list,
            "labels": y_true,
            "defect_types": defect_types,
        },
    }


def _plot_roc_comparison(ae_res: Optional[Dict[str, Any]], pc_res: Optional[Dict[str, Any]], out_path: Path, category: str) -> None:
    fig, ax = plt.subplots(figsize=(6.8, 5.2))
    for res, color in ((ae_res, "#38bdf8"), (pc_res, "#22c55e")):
        if not res:
            continue
        rc = res["image_metrics"]["roc_curve"]
        auc_val = res["image_metrics"]["roc_auc"]
        if rc["fpr"]:
            label = f"{res['model']} (AUC = {auc_val:.4f})" if auc_val is not None else res["model"]
            ax.plot(rc["fpr"], rc["tpr"], label=label, linewidth=2.2, color=color)
    ax.plot([0, 1], [0, 1], "k--", alpha=0.5, label="Random Baseline")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title(f"ROC Curve Comparison — {category}")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_qualitative_comparison(
    ae_res: Optional[Dict[str, Any]],
    pc_res: Optional[Dict[str, Any]],
    out_path: Path,
    category: str,
) -> None:
    ref = pc_res or ae_res
    if not ref:
        return
    samples = ref["_samples"]
    labels = samples["labels"]

    normal_idx = next((i for i, lbl in enumerate(labels) if lbl == 0), None)
    defect_idx = next((i for i, lbl in enumerate(labels) if lbl == 1), None)
    chosen = [idx for idx in (normal_idx, defect_idx) if idx is not None]
    if not chosen:
        return

    cols = 5 if (ae_res and pc_res) else 3
    fig, axes = plt.subplots(len(chosen), cols, figsize=(3.3 * cols, 3.6 * len(chosen)))
    if len(chosen) == 1:
        axes = np.expand_dims(axes, axis=0)

    for row_i, idx in enumerate(chosen):
        orig = samples["originals"][idx]
        gt = samples["masks"][idx]
        dt = samples["defect_types"][idx]

        col_idx = 0
        axes[row_i, col_idx].imshow(orig)
        axes[row_i, col_idx].set_title(f"Input ({dt})")
        axes[row_i, col_idx].axis("off")
        col_idx += 1

        axes[row_i, col_idx].imshow(gt, cmap="gray")
        axes[row_i, col_idx].set_title("Ground Truth Mask")
        axes[row_i, col_idx].axis("off")
        col_idx += 1

        if ae_res:
            ae_s = ae_res["_samples"]
            ae_cal = ae_res.get("calibration", {})
            ae_thr = float(ae_res["image_metrics"]["threshold"])
            ae_norm = normalize_anomaly_map(
                ae_s["maps"][idx],
                ref_min=ae_cal.get("pixel_ref_min"),
                ref_max=max(float(ae_cal.get("pixel_ref_max", 1e-6)) * 2.0, ae_thr * 1.6, float(ae_s["maps"][idx].max())),
            )
            ae_overlay = overlay_heatmap_on_image(ae_s["originals"][idx], render_heatmap_rgb(ae_norm), ae_norm)
            axes[row_i, col_idx].imshow(ae_s["recons"][idx])
            axes[row_i, col_idx].set_title(f"AE Recon (s={ae_s['scores'][idx]:.4f})")
            axes[row_i, col_idx].axis("off")
            col_idx += 1

            axes[row_i, col_idx].imshow(ae_overlay)
            axes[row_i, col_idx].set_title("AE Heatmap")
            axes[row_i, col_idx].axis("off")
            col_idx += 1

        if pc_res:
            pc_s = pc_res["_samples"]
            pc_cal = pc_res.get("calibration", {})
            pc_thr = float(pc_res["image_metrics"]["threshold"])
            pc_norm = normalize_anomaly_map(
                pc_s["maps"][idx],
                ref_min=pc_cal.get("pixel_ref_min"),
                ref_max=max(float(pc_cal.get("pixel_ref_max", 1e-6)) * 2.0, pc_thr * 1.6, float(pc_s["maps"][idx].max())),
            )
            pc_overlay = overlay_heatmap_on_image(pc_s["originals"][idx], render_heatmap_rgb(pc_norm), pc_norm)
            axes[row_i, col_idx].imshow(pc_overlay)
            axes[row_i, col_idx].set_title(f"PatchCore (s={pc_s['scores'][idx]:.4f})")
            axes[row_i, col_idx].axis("off")

    fig.suptitle(f"Anomaly Heatmap Comparison — {category}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def run_category_evaluation(
    category: str = "bottle",
    dataset_root: Path = DATASET_ROOT,
    autoencoder_dir: Path = AUTOENCODER_ARTIFACTS_DIR,
    patchcore_dir: Path = PATCHCORE_ARTIFACTS_DIR,
    results_dir: Path = EXPERIMENT_RESULTS_DIR,
) -> Dict[str, Any]:
    """Run genuine evaluation for Autoencoder and PatchCore on the same category test split."""
    manager = MVTecDatasetManager(dataset_root)
    test_records = manager.get_test_samples(category, verify_images=True)

    ae_res: Optional[Dict[str, Any]] = None
    pc_res: Optional[Dict[str, Any]] = None

    if (Path(autoencoder_dir) / category / "best_model.pt").is_file():
        ae_res = evaluate_autoencoder_on_test(category, test_records, autoencoder_dir=autoencoder_dir)
    if (Path(patchcore_dir) / category / "memory_bank.npy").is_file():
        pc_res = evaluate_patchcore_on_test(category, test_records, patchcore_dir=patchcore_dir)

    if ae_res is None and pc_res is None:
        raise FileNotFoundError(f"No trained model artifacts found for category '{category}'.")

    cat_results_dir = Path(results_dir) / category
    cat_results_dir.mkdir(parents=True, exist_ok=True)

    _plot_roc_comparison(ae_res, pc_res, cat_results_dir / "roc_comparison.png", category=category)
    _plot_qualitative_comparison(ae_res, pc_res, cat_results_dir / "heatmap_comparison.png", category=category)

    table_rows: List[Dict[str, Any]] = []
    clean_models: Dict[str, Any] = {}
    for res in (ae_res, pc_res):
        if res is None:
            continue
        im = res["image_metrics"]
        table_rows.append(
            {
                "Model": res["model"],
                "Category": category,
                "Image ROC-AUC": im["roc_auc"],
                "Image PR-AUC": im["pr_auc"],
                "Precision": round(im["precision"], 4),
                "Recall": round(im["recall"], 4),
                "F1-Score": round(im["f1_score"], 4),
                "Pixel AUROC": round(res["pixel_auroc"], 4) if res["pixel_auroc"] is not None else None,
                "Threshold": round(im["threshold"], 6),
                "Inference (ms/img)": res["mean_inference_ms"],
                "Artifact Size (MB)": res["artifact_size_mb"],
            }
        )
        serializable = {k: v for k, v in res.items() if k != "_samples"}
        clean_models[res["model"]] = serializable

    df = pd.DataFrame(table_rows)
    df.to_csv(cat_results_dir / "comparison_table.csv", index=False)

    summary_payload = {
        "category": category,
        "test_total": len(test_records),
        "models": clean_models,
        "roc_plot": str(cat_results_dir / "roc_comparison.png"),
        "heatmap_plot": str(cat_results_dir / "heatmap_comparison.png"),
        "comparison_csv": str(cat_results_dir / "comparison_table.csv"),
    }
    (cat_results_dir / "evaluation_summary.json").write_text(
        json.dumps(summary_payload, indent=2), encoding="utf-8"
    )
    logger.info("Evaluation saved for '%s':\n%s", category, df.to_string(index=False))
    return summary_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate and compare Autoencoder vs PatchCore.")
    parser.add_argument("--category", default="bottle")
    args = parser.parse_args()
    run_category_evaluation(category=args.category)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
