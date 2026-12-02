"""Anomaly map post-processing, normalization, heatmap rendering, and contour localization."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np


def smooth_anomaly_map(raw_map: np.ndarray, sigma: float = 4.0) -> np.ndarray:
    """Apply Gaussian smoothing to a 2D spatial anomaly map."""
    if raw_map.ndim != 2:
        raise ValueError(f"Expected 2D anomaly map, got shape {raw_map.shape}")
    arr = raw_map.astype(np.float32)
    if sigma <= 0.0:
        return arr
    ksize = max(3, int(round(sigma * 4)) | 1)
    return cv2.GaussianBlur(arr, (ksize, ksize), sigmaX=sigma, sigmaY=sigma)


def normalize_anomaly_map(
    smoothed_map: np.ndarray,
    ref_min: Optional[float] = None,
    ref_max: Optional[float] = None,
) -> np.ndarray:
    """Normalize anomaly map to [0, 1] using reference bounds when available."""
    arr = smoothed_map.astype(np.float32)
    low = float(arr.min()) if ref_min is None else float(ref_min)
    high = float(arr.max()) if ref_max is None else float(ref_max)
    denom = max(high - low, 1e-8)
    norm = (arr - low) / denom
    return np.clip(norm, 0.0, 1.0)


def render_heatmap_rgb(normalized_map: np.ndarray, colormap: int = cv2.COLORMAP_JET) -> np.ndarray:
    """Convert a [0, 1] 2D anomaly map into an RGB uint8 heatmap."""
    uint8_map = np.clip(normalized_map * 255.0, 0, 255).astype(np.uint8)
    bgr = cv2.applyColorMap(uint8_map, colormap)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def overlay_heatmap_on_image(
    image_rgb: np.ndarray,
    heatmap_rgb: np.ndarray,
    normalized_map: np.ndarray,
    alpha: float = 0.65,
    cutoff: float = 0.22,
) -> np.ndarray:
    """Blend anomaly heatmap over original RGB image, keeping clean regions 100% transparent.

    Prevents washed-out pastel tints over white backgrounds and normal object surfaces
    by applying a smooth non-linear alpha ramp that is zero below the normal baseline cutoff.
    """
    if image_rgb.shape[:2] != heatmap_rgb.shape[:2]:
        heatmap_rgb = cv2.resize(heatmap_rgb, (image_rgb.shape[1], image_rgb.shape[0]))
        normalized_map = cv2.resize(normalized_map, (image_rgb.shape[1], image_rgb.shape[0]))

    base = image_rgb.astype(np.float32)
    heat = heatmap_rgb.astype(np.float32)

    # Clean threshold: areas with normalized anomaly score below cutoff remain 100% original RGB (alpha = 0)
    active_mask = np.clip((normalized_map - cutoff) / (1.0 - cutoff + 1e-8), 0.0, 1.0)
    # Smooth Hermite S-curve for professional industrial visual transition
    smooth_alpha = (active_mask * active_mask * (3.0 - 2.0 * active_mask) * alpha)[..., None]
    blended = (1.0 - smooth_alpha) * base + smooth_alpha * heat
    return np.clip(blended, 0, 255).astype(np.uint8)


def extract_suspicious_regions(
    image_rgb: np.ndarray,
    normalized_map: np.ndarray,
    region_threshold: float = 0.50,
    min_area_px: int = 30,
) -> Tuple[np.ndarray, List[Dict[str, int | float]]]:
    """Highlight suspicious regions with contours and return bounding box metadata."""
    # Ensure anomaly map is upscaled to original image resolution for accurate pixel coordinates
    H_img, W_img = image_rgb.shape[:2]
    if normalized_map.shape[:2] != (H_img, W_img):
        norm_up = cv2.resize(normalized_map, (W_img, H_img), interpolation=cv2.INTER_LINEAR)
    else:
        norm_up = normalized_map

    binary = (norm_up >= region_threshold).astype(np.uint8) * 255
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    annotated = image_rgb.copy()
    regions: List[Dict[str, int | float]] = []
    for cnt in contours:
        area = int(cv2.contourArea(cnt))
        if area < min_area_px:
            continue
        x, y, w, h = cv2.boundingRect(cnt)
        peak_intensity = float(norm_up[y : y + h, x : x + w].max())
        cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 229, 255), 2)
        cv2.drawContours(annotated, [cnt], -1, (255, 82, 82), 1)
        regions.append(
            {
                "x": int(x),
                "y": int(y),
                "width": int(w),
                "height": int(h),
                "area_px": area,
                "peak_intensity": round(peak_intensity, 4),
            }
        )
    regions.sort(key=lambda r: float(r["peak_intensity"]), reverse=True)
    return annotated, regions
