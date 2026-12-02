"""Validation-only anomaly threshold and map-normalization calibration."""

from __future__ import annotations

from typing import Dict

import numpy as np


def calibrate_threshold_from_validation(
    val_scores: np.ndarray,
    val_maps: np.ndarray | None = None,
    k_std: float = 3.0,
) -> Dict[str, float]:
    """Calibrate decision threshold and pixel map bounds strictly on normal validation samples."""
    scores = np.asarray(val_scores, dtype=np.float64)
    if scores.size == 0:
        raise ValueError("Cannot calibrate threshold from empty validation scores.")

    mean = float(np.mean(scores))
    std = float(np.std(scores))
    p95 = float(np.percentile(scores, 95))
    p99 = float(np.percentile(scores, 99))
    vmax = float(np.max(scores))
    vmin = float(np.min(scores))

    # Combine statistical upper bound with empirical validation tail; fallback if std==0.
    stat_thresh = mean + k_std * std if std > 1e-12 else vmax * 1.1
    threshold = float(max(stat_thresh, p99))

    stats: Dict[str, float] = {
        "threshold": threshold,
        "val_min": vmin,
        "val_max": vmax,
        "val_mean": mean,
        "val_std": std,
        "val_p95": p95,
        "val_p99": p99,
        "k_std": float(k_std),
    }

    if val_maps is not None and val_maps.size > 0:
        maps = np.asarray(val_maps, dtype=np.float32)
        stats["pixel_ref_min"] = float(np.percentile(maps, 1))
        stats["pixel_ref_max"] = float(np.percentile(maps, 99.9))
    return stats
