"""Genuine quantitative evaluation metrics for image-level and pixel-level anomaly detection."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from sklearn.metrics import (
    auc,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def compute_image_level_metrics(
    y_true: Sequence[int],
    y_scores: Sequence[float],
    threshold: float,
) -> Dict[str, Any]:
    """Calculate image-level classification and ranking metrics using a pre-calibrated threshold."""
    labels = np.asarray(y_true, dtype=np.int64)
    scores = np.asarray(y_scores, dtype=np.float64)
    if labels.size == 0 or scores.size != labels.size:
        raise ValueError("y_true and y_scores must be non-empty and equal in length.")

    preds = (scores > threshold).astype(np.int64)
    tn, fp, fn, tp = confusion_matrix(labels, preds, labels=[0, 1]).ravel()

    unique_classes = np.unique(labels)
    if unique_classes.size == 2:
        roc_auc = float(roc_auc_score(labels, scores))
        pr_auc = float(average_precision_score(labels, scores))
        fpr, tpr, _ = roc_curve(labels, scores)
        prec_curve, rec_curve, _ = precision_recall_curve(labels, scores)
        roc_points = {"fpr": [float(x) for x in fpr], "tpr": [float(y) for y in tpr]}
        pr_points = {"precision": [float(p) for p in prec_curve], "recall": [float(r) for r in rec_curve]}
    else:
        roc_auc = None
        pr_auc = None
        roc_points = {"fpr": [], "tpr": []}
        pr_points = {"precision": [], "recall": []}

    precision = float(precision_score(labels, preds, zero_division=0))
    recall = float(recall_score(labels, preds, zero_division=0))
    f1 = float(f1_score(labels, preds, zero_division=0))
    accuracy = float(np.mean(preds == labels))

    return {
        "roc_auc": roc_auc,
        "pr_auc": pr_auc,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "accuracy": accuracy,
        "threshold": float(threshold),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "roc_curve": roc_points,
        "pr_curve": pr_points,
        "total_samples": int(labels.size),
        "normal_samples": int(np.sum(labels == 0)),
        "defective_samples": int(np.sum(labels == 1)),
    }


def compute_pixel_level_auroc(
    gt_masks: Sequence[np.ndarray],
    pred_maps: Sequence[np.ndarray],
    valid_mask_flags: Optional[Sequence[bool]] = None,
) -> Optional[float]:
    """Compute pixel-level ROC-AUC across images with valid ground-truth masks."""
    selected_masks: List[np.ndarray] = []
    selected_maps: List[np.ndarray] = []

    for idx, (mask, amap) in enumerate(zip(gt_masks, pred_maps)):
        if valid_mask_flags is not None and not valid_mask_flags[idx]:
            continue
        selected_masks.append((np.asarray(mask) > 0).astype(np.uint8).ravel())
        selected_maps.append(np.asarray(amap, dtype=np.float32).ravel())

    if not selected_masks:
        return None

    y_pix = np.concatenate(selected_masks, axis=0)
    s_pix = np.concatenate(selected_maps, axis=0)
    if np.unique(y_pix).size < 2:
        return None
    return float(roc_auc_score(y_pix, s_pix))


def compute_per_defect_breakdown(
    defect_types: Sequence[str],
    y_true: Sequence[int],
    y_scores: Sequence[float],
    threshold: float,
) -> List[Dict[str, Any]]:
    """Compute detection rate per defect subclass."""
    groups: Dict[str, List[Tuple[int, float]]] = {}
    for dt, yt, ys in zip(defect_types, y_true, y_scores):
        groups.setdefault(dt, []).append((int(yt), float(ys)))

    rows: List[Dict[str, Any]] = []
    for dt, items in sorted(groups.items()):
        labels = np.array([x[0] for x in items])
        scores = np.array([x[1] for x in items])
        preds = (scores > threshold).astype(int)
        correct = int(np.sum(preds == labels))
        rows.append(
            {
                "defect_type": dt,
                "count": len(items),
                "mean_score": round(float(scores.mean()), 6),
                "correct_predictions": correct,
                "accuracy_or_recall": round(correct / len(items), 4),
            }
        )
    return rows


def safe_auc_from_curve(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    if len(x) < 2 or len(y) < 2:
        return None
    return float(auc(x, y))
