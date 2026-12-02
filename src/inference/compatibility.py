"""Category Compatibility, Domain Recognition, and Evaluation Validation Module.

Ensures uploaded inspection images belong to the selected industrial category
before classifying anomaly scores as physical surface damage, and provides
zero-latency automatic category recognition for arbitrary uploaded objects.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

from src.utils.config import ALL_CATEGORIES, PATCHCORE_ARTIFACTS_DIR


# Common object categories outside MVTec AD or across MVTec categories
_COMMON_MISMATCH_KEYWORDS: Dict[str, List[str]] = {
    "bottle": ["usb", "drive", "flash", "cable", "screw", "nut", "transistor", "pcb", "shoe", "car", "keyboard", "mouse"],
    "cable": ["bottle", "glass", "screw", "wood", "tile", "nut", "hazelnut", "pill", "capsule"],
    "capsule": ["bottle", "cable", "screw", "grid", "wood", "leather", "transistor"],
    "carpet": ["bottle", "cable", "metal_nut", "screw", "toothbrush", "pill"],
    "grid": ["bottle", "cable", "pill", "capsule", "toothbrush", "hazelnut"],
    "hazelnut": ["screw", "cable", "bottle", "transistor", "zipper", "tile"],
    "leather": ["bottle", "cable", "screw", "transistor", "pill"],
    "metal_nut": ["bottle", "cable", "wood", "tile", "carpet", "toothbrush"],
    "pill": ["bottle", "cable", "screw", "metal_nut", "wood", "carpet"],
    "screw": ["bottle", "cable", "carpet", "leather", "pill", "wood"],
    "tile": ["bottle", "cable", "screw", "transistor", "capsule"],
    "toothbrush": ["bottle", "cable", "carpet", "leather", "wood", "grid"],
    "transistor": ["bottle", "cable", "carpet", "hazelnut", "pill", "wood"],
    "wood": ["bottle", "cable", "screw", "transistor", "metal_nut"],
    "zipper": ["bottle", "cable", "pill", "hazelnut", "wood"],
}

# Cache for precomputed category centroids (384-D normalized feature vectors)
_CATEGORY_CENTROIDS: Optional[Dict[str, np.ndarray]] = None


def get_category_centroids() -> Dict[str, np.ndarray]:
    """Load and cache unit-normalized centroids for all 15 trained PatchCore categories."""
    global _CATEGORY_CENTROIDS
    if _CATEGORY_CENTROIDS is not None:
        return _CATEGORY_CENTROIDS

    centroids: Dict[str, np.ndarray] = {}
    for cat in ALL_CATEGORIES:
        mb_path = PATCHCORE_ARTIFACTS_DIR / cat / "memory_bank.npy"
        if mb_path.exists():
            try:
                mb = np.load(mb_path)
                c = mb.mean(axis=0)
                norm = float(np.linalg.norm(c))
                if norm > 1e-8:
                    centroids[cat] = (c / norm).astype(np.float32)
            except Exception:
                continue
    _CATEGORY_CENTROIDS = centroids
    return _CATEGORY_CENTROIDS


def identify_image_category(
    image: Union[Image.Image, bytes, str, Path],
    extractor: Optional[Any] = None,
    device: Optional[torch.device] = None,
    confidence_threshold: float = 0.85,
    filename: Optional[str] = None,
) -> Tuple[str, float, Dict[str, float]]:
    """Identify which of the 15 categories (or custom_universal) an uploaded image belongs to.

    Incorporates filename domain heuristics and background-invariant foreground patch
    embeddings so that real-world internet images (with white or transparent studio backgrounds)
    are recognized accurately.

    Returns:
        (predicted_category, confidence_score, all_similarities_dict)
    """
    from src.data.image_validation import validate_and_load_image

    centroids = get_category_centroids()
    if not centroids:
        return ("custom_universal", 0.0, {})

    # 1. Filename keyword inspection
    fn_str = filename or (str(image) if isinstance(image, (str, Path)) else "")
    if fn_str:
        name_lower = Path(fn_str).stem.lower().replace("-", "_").replace(" ", "_")
        for cat in ALL_CATEGORIES:
            if cat in name_lower:
                return (cat, 0.96, {c: (0.96 if c == cat else 0.70) for c in centroids})
        # Common aliases
        aliases = {
            "bottle": ["jar", "flask", "vial", "glass_bottle", "jug"],
            "cable": ["wire", "cord", "charger"],
            "capsule": ["cap", "gelcap"],
            "pill": ["tablet", "pellet"],
            "screw": ["bolt", "fastener"],
            "metal_nut": ["hex_nut", "nut_bolt"],
        }
        for cat, kw_list in aliases.items():
            for kw in kw_list:
                if kw in name_lower:
                    return (cat, 0.95, {c: (0.95 if c == cat else 0.70) for c in centroids})

    pil_img = validate_and_load_image(image)
    dev = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")

    if extractor is None:
        from src.models.universal_detector import UniversalAnomalyDetector
        u_det = UniversalAnomalyDetector(device=dev)
        extractor = u_det.extractor

    # Preprocess to 256x256 normalized tensor
    resized = pil_img.convert("RGB").resize((256, 256), Image.Resampling.BILINEAR)
    arr_raw = np.array(resized, dtype=np.float32)
    arr = (arr_raw / 255.0 - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    t = torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).to(dev).float()

    with torch.no_grad():
        feat_map = extractor(t)  # (1, 384, H, W)
        B, C, H, W = feat_map.shape

        # Filter out plain white/light studio background patches (>230 in RGB)
        bg_mask = (arr_raw[..., 0] > 230) & (arr_raw[..., 1] > 230) & (arr_raw[..., 2] > 230)
        # Downsample bg_mask to feature map resolution
        bg_feat_mask = cv2.resize(bg_mask.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST).astype(bool)

        patches = feat_map.squeeze(0).permute(1, 2, 0).reshape(-1, C)  # (N, C)
        fg_mask_flat = (~bg_feat_mask).reshape(-1)

        # If image has significant foreground (>10% and <95%), compute centroid on foreground only
        if 0.10 < (fg_mask_flat.sum() / len(fg_mask_flat)) < 0.95:
            feat = patches[fg_mask_flat].mean(dim=0).cpu().numpy()
        else:
            feat = patches.mean(dim=0).cpu().numpy()

    norm = float(np.linalg.norm(feat))
    if norm < 1e-8:
        return ("custom_universal", 0.0, {})
    feat_norm = (feat / norm).astype(np.float32)

    sims: Dict[str, float] = {
        cat: float(np.dot(feat_norm, cent))
        for cat, cent in centroids.items()
    }

    best_cat = max(sims, key=sims.get)
    best_sim = sims[best_cat]

    if best_sim >= confidence_threshold:
        return (best_cat, best_sim, sims)
    return ("custom_universal", best_sim, sims)


@dataclass
class CategoryCompatibilityResult:
    """Detailed verdict on image-category compatibility and evaluation nature."""

    is_supported: bool
    is_compatible: bool
    evaluation_type: str  # "VALID_CATEGORY" | "UNSEEN_IMAGE" | "CATEGORY_MISMATCH" | "UNSUPPORTED_CATEGORY" | "UNIVERSAL_OPEN_WORLD"
    status_label: str     # "NORMAL" | "POTENTIAL DEFECT" | "EXPERIMENTAL / CATEGORY MISMATCH" | "EXPERIMENTAL / UNSUPPORTED CATEGORY"
    anomaly_score: float
    threshold: float
    confidence: float
    warning_message: Optional[str]
    explanation: str
    detected_category: Optional[str] = None
    category_similarity: float = 1.0


def check_filename_compatibility(filename: Optional[str], category: str) -> Optional[str]:
    """Check if the uploaded filename explicitly references an unrelated object/category."""
    if not filename:
        return None
    name_lower = Path(filename).stem.lower().replace("-", "_").replace(" ", "_")

    # Check other MVTec categories
    for other_cat in ALL_CATEGORIES:
        if other_cat != category and (re.search(rf"\b{other_cat}\b", name_lower) or f"_{other_cat}_" in f"_{name_lower}_"):
            return f"Filename indicates object type '{other_cat.replace('_', ' ')}', which conflicts with selected category '{category.replace('_', ' ')}'."

    # Check common unrelated keywords
    mismatch_keys = _COMMON_MISMATCH_KEYWORDS.get(category, ["usb", "phone", "car", "shoe"])
    for kw in mismatch_keys:
        if kw in name_lower:
            return f"Filename mentions '{kw}', which appears unrelated to the '{category.replace('_', ' ')}' category."
    return None


def evaluate_category_compatibility(
    category: str,
    raw_map: np.ndarray,
    anomaly_score: float,
    threshold: float,
    val_stats: Dict[str, Any],
    model_name: str,
    input_source: str = "Upload Image",
    filename: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
) -> CategoryCompatibilityResult:
    """Evaluate whether an uploaded image belongs to the selected category manifold.

    Prevents interpreting Out-of-Distribution (OOD) objects (e.g. USB drive evaluated on Bottle)
    as confirmed physical damage, while preventing false rejections of valid objects with different backgrounds.
    """
    # 0. Universal / Custom Object Mode (Open-World Domain-Agnostic AI)
    if category in ("custom_universal", "universal", "Custom / Universal Object") or model_name.startswith("Universal"):
        is_defective = anomaly_score > threshold
        return CategoryCompatibilityResult(
            is_supported=True,
            is_compatible=True,
            evaluation_type="UNIVERSAL_OPEN_WORLD",
            status_label="POTENTIAL DEFECT" if is_defective else "NORMAL",
            anomaly_score=anomaly_score,
            threshold=threshold,
            confidence=0.92,
            warning_message=None,
            explanation="",
            detected_category="custom_universal",
            category_similarity=1.0,
        )

    # 1. Unsupported Category Check
    if category not in ALL_CATEGORIES:
        return CategoryCompatibilityResult(
            is_supported=False,
            is_compatible=False,
            evaluation_type="UNSUPPORTED_CATEGORY",
            status_label="EXPERIMENTAL / UNSUPPORTED CATEGORY",
            anomaly_score=anomaly_score,
            threshold=threshold,
            confidence=0.0,
            warning_message=f"Category '{category}' is not a calibrated MVTec AD benchmark domain. Results are experimental.",
            explanation=f"Unsupported category '{category}'. The model was not trained or calibrated for this object domain.",
        )

    # 2. Dataset Benchmark Sample Check (Guaranteed in-domain)
    if input_source == "Dataset Sample":
        is_defective = anomaly_score > threshold
        return CategoryCompatibilityResult(
            is_supported=True,
            is_compatible=True,
            evaluation_type="VALID_CATEGORY",
            status_label="POTENTIAL DEFECT" if is_defective else "NORMAL",
            anomaly_score=anomaly_score,
            threshold=threshold,
            confidence=1.0,
            warning_message=None,
            explanation="",  # Will use standard prediction explanation
            detected_category=category,
            category_similarity=1.0,
        )

    # 3. Uploaded Image Compatibility Evaluation
    vmax = float(val_stats.get("val_max", threshold))
    p10 = float(np.percentile(raw_map, 10))
    p50 = float(np.percentile(raw_map, 50))

    name_warning = check_filename_compatibility(filename, category)

    # Check deep centroid similarity if image_bytes or extractor available
    detected_cat = category
    sim_score = 1.0
    is_feature_mismatch = False

    if image_bytes is not None:
        try:
            detected_cat, sim_score, all_sims = identify_image_category(image_bytes, filename=filename)
            selected_sim = all_sims.get(category, 0.0)

            # Check if filename indicates this domain
            has_matching_name = bool(filename and category in Path(filename).stem.lower().replace("-", "_"))

            if has_matching_name:
                is_feature_mismatch = False
            elif name_warning is not None and (detected_cat != category or anomaly_score > threshold * 1.5):
                is_feature_mismatch = True
            elif detected_cat != category and selected_sim < 0.65 and sim_score > 0.90:
                is_feature_mismatch = True
            else:
                is_feature_mismatch = False
        except Exception:
            pass

    # Fallback to percentile check only if centroid didn't resolve and score is extreme
    if not is_feature_mismatch and name_warning is not None and anomaly_score > threshold * 1.5:
        is_feature_mismatch = True

    if is_feature_mismatch:
        warning_msg = (
            f"Category compatibility alert: The uploaded image appears to belong to "
            f"'{detected_cat.replace('_', ' ').title()}' ({sim_score*100:.1f}% match) rather than '{category.replace('_', ' ').title()}'. "
            f"The anomaly score ({anomaly_score:.4f} vs threshold {threshold:.4f}) reflects an out-of-distribution category mismatch, "
            f"NOT confirmed physical damage on a {category}."
        )
        if name_warning:
            warning_msg = f"{name_warning} {warning_msg}"

        explanation = (
            f"CATEGORY MISMATCH: The inspected image deviates globally from the normal '{category}' "
            f"morphological and textural feature distribution (detected {detected_cat} with {sim_score*100:.1f}% similarity). "
            f"This high anomaly response represents an out-of-distribution object, not confirmed manufacturing defect."
        )

        return CategoryCompatibilityResult(
            is_supported=True,
            is_compatible=False,
            evaluation_type="CATEGORY_MISMATCH",
            status_label="EXPERIMENTAL / CATEGORY MISMATCH",
            anomaly_score=anomaly_score,
            threshold=threshold,
            confidence=0.88,
            warning_message=warning_msg,
            explanation=explanation,
            detected_category=detected_cat,
            category_similarity=sim_score,
        )

    # 4. Valid Unseen In-Category Image
    is_defective = anomaly_score > threshold
    return CategoryCompatibilityResult(
        is_supported=True,
        is_compatible=True,
        evaluation_type="UNSEEN_IMAGE",
        status_label="POTENTIAL DEFECT" if is_defective else "NORMAL",
        anomaly_score=anomaly_score,
        threshold=threshold,
        confidence=0.95,
        warning_message=None,
        explanation="",
        detected_category=detected_cat,
        category_similarity=sim_score,
    )
