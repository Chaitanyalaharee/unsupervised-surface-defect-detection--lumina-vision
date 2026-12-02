"""Universal & Open-World Visual Anomaly Detector for Arbitrary Industrial Objects.

Enables LUMINA VISION OS to inspect unseen objects outside the 15 MVTec AD benchmark
domains (e.g. circuit boards, smartphones, USB drives, medical tools, mechanical gears)
using self-similarity deep feature manifold discrepancy and few-shot prototype matching.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, BinaryIO, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np
import torch
import torch.nn.functional as F
import torchvision.models as models
from torchvision.models import ResNet18_Weights
from PIL import Image
from scipy.ndimage import gaussian_filter

from src.data.image_validation import validate_and_load_image
from src.inference.anomaly_maps import (
    extract_suspicious_regions,
    normalize_anomaly_map,
    overlay_heatmap_on_image,
    render_heatmap_rgb,
    smooth_anomaly_map,
)


class MultiScaleFeatureExtractor(torch.nn.Module):
    """Extracts hierarchical spatial embeddings from ResNet-18 (layer2 + layer3 = 384-D)."""

    def __init__(self, resnet_backbone: models.ResNet) -> None:
        super().__init__()
        self.conv1 = resnet_backbone.conv1
        self.bn1 = resnet_backbone.bn1
        self.relu = resnet_backbone.relu
        self.maxpool = resnet_backbone.maxpool
        self.layer1 = resnet_backbone.layer1
        self.layer2 = resnet_backbone.layer2
        self.layer3 = resnet_backbone.layer3

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.relu(self.bn1(self.conv1(x)))
        x = self.maxpool(x)
        x = self.layer1(x)
        f2 = self.layer2(x)
        f3 = self.layer3(f2)
        f3_up = F.interpolate(f3, size=f2.shape[-2:], mode="bilinear", align_corners=False)
        return torch.cat([f2, f3_up], dim=1)  # 128 + 256 = 384 channels


class UniversalAnomalyDetector:
    """Domain-agnostic visual anomaly detection engine for arbitrary physical objects."""

    def __init__(self, device: Optional[torch.device] = None) -> None:
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        weights = ResNet18_Weights.DEFAULT
        resnet = models.resnet18(weights=weights).eval().to(self.device)
        self.extractor = MultiScaleFeatureExtractor(resnet).eval().to(self.device)
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=self.device).view(1, 3, 1, 1)
        self.std = torch.tensor([0.229, 0.224, 0.225], device=self.device).view(1, 3, 1, 1)
        self._reference_bank: Optional[torch.Tensor] = None

    def _preprocess_pil(self, img: Image.Image, size: int = 256) -> torch.Tensor:
        resized = img.convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
        arr = np.array(resized, dtype=np.float32) / 255.0
        tensor = torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).to(self.device)
        return (tensor - self.mean) / self.std

    def calibrate_few_shot(self, reference_images: List[Union[Image.Image, bytes, str, Path]]) -> int:
        """Calibrate an in-memory prototype memory bank from 1-5 normal images of any custom object."""
        all_patches = []
        for item in reference_images:
            pil_img = validate_and_load_image(item)
            t = self._preprocess_pil(pil_img)
            with torch.no_grad():
                feat = self.extractor(t)
            B, C, H, W = feat.shape
            p = feat.permute(0, 2, 3, 1).reshape(-1, C)
            all_patches.append(F.normalize(p, p=2, dim=1))

        if not all_patches:
            return 0
        cat_patches = torch.cat(all_patches, dim=0)
        # Subsample to maximum 512 prototypes
        if len(cat_patches) > 512:
            indices = torch.randperm(len(cat_patches))[:512]
            self._reference_bank = cat_patches[indices]
        else:
            self._reference_bank = cat_patches
        return len(self._reference_bank)

    def clear_reference(self) -> None:
        self._reference_bank = None

    def predict(
        self,
        image_source: Union[Path, str, bytes, bytearray, BinaryIO, Image.Image],
        filename: Optional[str] = None,
        k_neighbors: int = 6,
        smooth_sigma: float = 3.5,
    ) -> Dict[str, Any]:
        """Inspect any arbitrary physical object and return localized anomaly outputs."""
        t0 = time.perf_counter()
        pil_img = validate_and_load_image(image_source, filename=filename)
        t_input = self._preprocess_pil(pil_img)

        with torch.no_grad():
            feat = self.extractor(t_input)

        B, C, H, W = feat.shape
        patches = feat.permute(0, 2, 3, 1).reshape(-1, C)
        patches_norm = F.normalize(patches, p=2, dim=1)

        # Mode A: Few-shot reference memory bank matching (if reference enrolled)
        if self._reference_bank is not None and len(self._reference_bank) > 0:
            dists = torch.cdist(patches_norm, self._reference_bank)
            min_dists = dists.min(dim=1)[0].cpu().numpy()
            raw_map = min_dists.reshape(H, W)
            score = float(np.percentile(raw_map, 99))
            threshold = 0.35  # Empirical few-shot threshold
            mode_desc = "Few-Shot Prototype Memory Bank"
        else:
            # Mode B: Universal Zero-Shot Self-Similarity & Manifold Outlier Analysis
            # In a uniform industrial surface/part, normal patches match other spatial tokens.
            # Flaws (scratches, dents, burns, particles) have low cosine similarity to all tokens.
            sim_matrix = torch.mm(patches_norm, patches_norm.t())  # (N, N)
            topk_sim, _ = torch.topk(sim_matrix, min(k_neighbors + 1, sim_matrix.shape[1]), dim=1)
            # Distance to the k-th nearest spatial token (excluding token itself)
            knn_dist = (1.0 - topk_sim[:, min(k_neighbors, topk_sim.shape[1] - 1)]).cpu().numpy()
            raw_map = knn_dist.reshape(H, W)

            # Suppress zero-padding edge convolution boundary artifacts
            if H > 4 and W > 4:
                raw_map[0, :] = raw_map[1, :]
                raw_map[-1, :] = raw_map[-2, :]
                raw_map[:, 0] = raw_map[:, 1]
                raw_map[:, -1] = raw_map[:, -2]

            inner_raw = raw_map[1:-1, 1:-1] if (H > 4 and W > 4) else raw_map
            p40 = float(np.percentile(inner_raw, 40))
            median_dist = float(np.median(inner_raw))
            max_dist = float(np.max(inner_raw))
            peak_patch = float(np.percentile(inner_raw, 99.0))

            # Calibrate threshold against baseline noise floor (avoids self-masking high-defect variance)
            threshold = float(np.clip(p40 * 1.95, 0.2700, 0.3200))
            contrast_ratio = max_dist / max(median_dist, 0.04)

            # Smooth with fine sigma (1.2 to 1.5) so fine structural cracks, fractures and chips remain crisp
            smoothed = smooth_anomaly_map(raw_map, sigma=min(smooth_sigma, 1.5))
            inner_smoothed = smoothed[1:-1, 1:-1] if (H > 4 and W > 4) else smoothed
            smooth_max = float(np.max(inner_smoothed))

            score = float(np.clip(max(smooth_max, peak_patch * 0.95), 0.0, 1.0))
            is_localized_defect = (contrast_ratio >= 1.70 and max_dist >= 0.27 and smooth_max >= 0.24)
            is_defective = (score > threshold) or is_localized_defect
            if is_localized_defect and score <= threshold:
                score = max_dist
            mode_desc = "Zero-Shot Spatial Manifold Outlier Analysis"

        # Threshold-aware anomaly map normalization
        ref_min = float(threshold * 0.50)
        ref_max = float(max(threshold * 1.35, float(smoothed.max())))
        norm_map = normalize_anomaly_map(smoothed, ref_min=ref_min, ref_max=ref_max)

        # Convert input PIL to 256x256 RGB array
        orig_256 = pil_img.convert("RGB").resize((256, 256), Image.Resampling.BILINEAR)
        original_rgb = np.array(orig_256, dtype=np.uint8)

        heatmap_rgb = render_heatmap_rgb(norm_map)
        overlay_rgb = overlay_heatmap_on_image(original_rgb, heatmap_rgb, norm_map)
        annotated_rgb, regions = extract_suspicious_regions(original_rgb, norm_map, region_threshold=0.55)

        is_defective = score > threshold
        status = "POTENTIAL DEFECT" if is_defective else "NORMAL"
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        if is_defective and regions:
            explanation = (
                f"UNIVERSAL OPEN-WORLD AI: Evaluated arbitrary object via {mode_desc}. "
                f"Peak anomaly score ({score:.4f}) exceeds self-calibrated threshold ({threshold:.4f}, ratio={score/threshold:.2f}x). "
                f"Localized {len(regions)} suspicious surface outlier region(s) with peak intensity {regions[0]['peak_intensity']:.2f}."
            )
        elif is_defective:
            explanation = (
                f"UNIVERSAL OPEN-WORLD AI: Evaluated arbitrary object via {mode_desc}. "
                f"Surface dispersion score ({score:.4f}) exceeds threshold ({threshold:.4f}), indicating structural irregularities."
            )
        else:
            explanation = (
                f"UNIVERSAL OPEN-WORLD AI: Evaluated arbitrary object via {mode_desc}. "
                f"Surface consistency score ({score:.4f}) is within normal manifold tolerance ({threshold:.4f}). "
                "No localized defect outliers detected."
            )

        return {
            "status": status,
            "is_defective": is_defective,
            "anomaly_score": score,
            "threshold": threshold,
            "processing_time_ms": round(elapsed_ms, 2),
            "original_rgb": original_rgb,
            "raw_map": smoothed,
            "normalized_map": norm_map,
            "heatmap_rgb": heatmap_rgb,
            "overlay_rgb": overlay_rgb,
            "annotated_regions_rgb": annotated_rgb,
            "suspicious_regions": regions,
            "explanation": explanation,
            "mode": mode_desc,
        }
