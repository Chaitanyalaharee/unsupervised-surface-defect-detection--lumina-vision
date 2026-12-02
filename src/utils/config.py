"""Central configuration for INDUSTRIAL AI VISION."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
DATASET_ROOT: Path = PROJECT_ROOT / "dataset" / "mvtec_ad"
ARTIFACTS_DIR: Path = PROJECT_ROOT / "artifacts"
AUTOENCODER_ARTIFACTS_DIR: Path = ARTIFACTS_DIR / "autoencoder"
PATCHCORE_ARTIFACTS_DIR: Path = ARTIFACTS_DIR / "patchcore"
EXPERIMENT_RESULTS_DIR: Path = ARTIFACTS_DIR / "experiment_results"
REPORTS_DIR: Path = PROJECT_ROOT / "reports"
DATABASE_PATH: Path = PROJECT_ROOT / "industrial_ai_vision.db"

OBJECT_CATEGORIES: Tuple[str, ...] = (
    "bottle",
    "cable",
    "capsule",
    "hazelnut",
    "metal_nut",
    "pill",
    "screw",
    "toothbrush",
    "transistor",
    "zipper",
)

TEXTURE_CATEGORIES: Tuple[str, ...] = (
    "carpet",
    "grid",
    "leather",
    "tile",
    "wood",
)

ALL_CATEGORIES: Tuple[str, ...] = OBJECT_CATEGORIES + TEXTURE_CATEGORIES

DEFAULT_IMAGE_SIZE: int = 256
IMAGENET_MEAN: Tuple[float, float, float] = (0.485, 0.456, 0.406)
IMAGENET_STD: Tuple[float, float, float] = (0.229, 0.224, 0.225)
SUPPORTED_IMAGE_EXTENSIONS: Tuple[str, ...] = (
    ".png",
    ".jpg",
    ".jpeg",
    ".bmp",
    ".tif",
    ".tiff",
    ".webp",
    ".jfif",
    ".avif",
    ".gif",
)
MAX_UPLOAD_SIZE_BYTES: int = 25 * 1024 * 1024  # 25 MB


@dataclass(frozen=True)
class AugmentationPolicy:
    """Category-specific augmentation rules that preserve defect semantics."""

    allow_horizontal_flip: bool
    allow_vertical_flip: bool
    max_rotation_degrees: float
    allow_translation: bool
    max_translate_fraction: float
    allow_zoom: bool
    zoom_range: Tuple[float, float]
    brightness_jitter: float
    contrast_jitter: float
    rationale: str


# Conservative, geometry-aware augmentation rules per MVTec AD category.
CATEGORY_AUGMENTATION_POLICY: Dict[str, AugmentationPolicy] = {
    "bottle": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=15.0,
        allow_translation=True,
        max_translate_fraction=0.03,
        allow_zoom=True,
        zoom_range=(0.95, 1.05),
        brightness_jitter=0.08,
        contrast_jitter=0.08,
        rationale="Top-down circular bottle base is rotationally symmetric; mild flips/rotations preserve ring geometry.",
    ),
    "cable": AugmentationPolicy(
        allow_horizontal_flip=False,
        allow_vertical_flip=False,
        max_rotation_degrees=5.0,
        allow_translation=True,
        max_translate_fraction=0.02,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Cable wire color/slot ordering is position-sensitive; flips could alter expected wire layout.",
    ),
    "capsule": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=False,
        max_rotation_degrees=3.0,
        allow_translation=True,
        max_translate_fraction=0.02,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Capsules have printed text and fixed orientation; avoid vertical flips and large rotations.",
    ),
    "hazelnut": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=30.0,
        allow_translation=True,
        max_translate_fraction=0.04,
        allow_zoom=True,
        zoom_range=(0.95, 1.05),
        brightness_jitter=0.08,
        contrast_jitter=0.08,
        rationale="Hazelnuts appear in arbitrary orientations on inspection belts.",
    ),
    "metal_nut": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=20.0,
        allow_translation=True,
        max_translate_fraction=0.03,
        allow_zoom=True,
        zoom_range=(0.96, 1.04),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Metal nuts are approximately symmetric under mild rotations and flips.",
    ),
    "pill": AugmentationPolicy(
        allow_horizontal_flip=False,
        allow_vertical_flip=False,
        max_rotation_degrees=5.0,
        allow_translation=True,
        max_translate_fraction=0.02,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.05,
        contrast_jitter=0.05,
        rationale="Pills contain imprinted markings/logos where flips invert text semantics.",
    ),
    "screw": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=25.0,
        allow_translation=True,
        max_translate_fraction=0.03,
        allow_zoom=True,
        zoom_range=(0.96, 1.04),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Screws occur at varied orientations; small geometric perturbations remain realistic.",
    ),
    "toothbrush": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=False,
        max_rotation_degrees=3.0,
        allow_translation=True,
        max_translate_fraction=0.02,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Toothbrush head/handle vertical alignment is fixed; vertical flips break semantic layout.",
    ),
    "transistor": AugmentationPolicy(
        allow_horizontal_flip=False,
        allow_vertical_flip=False,
        max_rotation_degrees=2.0,
        allow_translation=True,
        max_translate_fraction=0.015,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.05,
        contrast_jitter=0.05,
        rationale="Transistor leads and orientation are strictly structured; missing/misplaced leads are defects.",
    ),
    "zipper": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=2.0,
        allow_translation=True,
        max_translate_fraction=0.02,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Zipper teeth run along a strict axis; avoid strong rotations that introduce border artifacts.",
    ),
    "carpet": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=10.0,
        allow_translation=False,
        max_translate_fraction=0.0,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Carpet texture is largely isotropic; avoid edge padding from translations.",
    ),
    "grid": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=0.0,
        allow_translation=False,
        max_translate_fraction=0.0,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.05,
        contrast_jitter=0.05,
        rationale="Grid regularity is sensitive to rotation/interpolation artifacts; limit to flips and mild lighting.",
    ),
    "leather": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=10.0,
        allow_translation=False,
        max_translate_fraction=0.0,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Leather grain permits flips and small rotations without distorting surface defects.",
    ),
    "tile": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=5.0,
        allow_translation=False,
        max_translate_fraction=0.0,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Tile texture is near-isotropic; avoid translation border padding.",
    ),
    "wood": AugmentationPolicy(
        allow_horizontal_flip=True,
        allow_vertical_flip=True,
        max_rotation_degrees=0.0,
        allow_translation=False,
        max_translate_fraction=0.0,
        allow_zoom=False,
        zoom_range=(1.0, 1.0),
        brightness_jitter=0.06,
        contrast_jitter=0.06,
        rationale="Wood grain directionality should not be rotated arbitrarily; flips preserve grain lines.",
    ),
}


def ensure_project_dirs() -> None:
    """Create standard workspace directories if they do not exist."""
    for path in (
        DATASET_ROOT,
        ARTIFACTS_DIR,
        AUTOENCODER_ARTIFACTS_DIR,
        PATCHCORE_ARTIFACTS_DIR,
        EXPERIMENT_RESULTS_DIR,
        REPORTS_DIR,
    ):
        path.mkdir(parents=True, exist_ok=True)
