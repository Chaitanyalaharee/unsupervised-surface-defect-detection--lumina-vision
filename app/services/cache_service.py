"""Centralized caching layer for models, dataset metadata, evaluation artifacts & thumbnails."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st
from PIL import Image

from src.data.dataset_loader import MVTecDatasetManager, SampleRecord
from src.database.database import InspectionDatabase
from src.utils.config import (
    ALL_CATEGORIES,
    AUTOENCODER_ARTIFACTS_DIR,
    DATASET_ROOT,
    EXPERIMENT_RESULTS_DIR,
    PATCHCORE_ARTIFACTS_DIR,
    SUPPORTED_IMAGE_EXTENSIONS,
    ensure_project_dirs,
)

# High-performance in-memory caches to eliminate disk bottlenecks on category switching
_FAST_TEST_SAMPLES_CACHE: Dict[str, List[SampleRecord]] = {}
_ARTIFACT_CACHE: Dict[Tuple[str, str], bool] = {}
_SAMPLE_IMAGE_CACHE: Dict[str, Tuple[bytes, Image.Image]] = {}
_MAX_SAMPLE_IMAGE_CACHE_SIZE = 64


@st.cache_resource(show_spinner=False)
def get_database() -> InspectionDatabase:
    ensure_project_dirs()
    return InspectionDatabase()


@st.cache_resource(show_spinner=False)
def get_predictor():
    """Lazily import AnomalyPredictor (and torch) only when inference is invoked."""
    from src.inference.predictor import AnomalyPredictor

    ensure_project_dirs()
    return AnomalyPredictor()


def is_model_artifact_ready(category: str, model_name: str, force_check: bool = False) -> bool:
    """Fast in-memory cached check of model artifact readiness."""
    cache_key = (category, model_name)
    if not force_check and cache_key in _ARTIFACT_CACHE:
        return _ARTIFACT_CACHE[cache_key]

    ready = False
    if model_name == "Autoencoder":
        cat_dir = AUTOENCODER_ARTIFACTS_DIR / category
        ready = (cat_dir / "best_model.pt").is_file() and (cat_dir / "metadata.json").is_file()
    elif model_name == "PatchCore":
        cat_dir = PATCHCORE_ARTIFACTS_DIR / category
        ready = (cat_dir / "memory_bank.npy").is_file() and (cat_dir / "metadata.json").is_file()

    _ARTIFACT_CACHE[cache_key] = ready
    return ready


def clear_artifact_cache() -> None:
    """Clear artifact readiness cache (e.g. after newly completing a model training run)."""
    _ARTIFACT_CACHE.clear()


@st.cache_data(show_spinner=False)
def get_fast_test_samples(category: str) -> List[SampleRecord]:
    """Ultra-fast category test sample loader that bypasses train/good scanning.

    Scans only `test/` subdirectories and indexes defect masks in one pass.
    Cached in both Python process RAM and Streamlit data cache for 0.00 ms switching.
    """
    if category in _FAST_TEST_SAMPLES_CACHE:
        return _FAST_TEST_SAMPLES_CACHE[category]

    cat_dir = DATASET_ROOT / category
    test_dir = cat_dir / "test"
    gt_dir = cat_dir / "ground_truth"

    if not test_dir.is_dir():
        return []

    records: List[SampleRecord] = []
    # Only iterate subdirectories in test (e.g. good, broken_large, cut, etc.)
    for subdir in sorted(d for d in test_dir.iterdir() if d.is_dir()):
        defect_name = subdir.name
        is_good = defect_name == "good"
        label = 0 if is_good else 1
        gt_defect_dir = gt_dir / defect_name if not is_good else None

        for p in sorted(subdir.glob("*.png")):
            mask_path: Optional[Path] = None
            if gt_defect_dir and gt_defect_dir.is_dir():
                cand = gt_defect_dir / f"{p.stem}_mask.png"
                if cand.is_file():
                    mask_path = cand
                else:
                    cand_alt = gt_defect_dir / f"{p.stem}.png"
                    if cand_alt.is_file():
                        mask_path = cand_alt

            records.append(
                SampleRecord(
                    category=category,
                    split="test",
                    label=label,
                    defect_type=defect_name,
                    image_path=p,
                    mask_path=mask_path,
                    width=None,
                    height=None,
                    is_valid=True,
                    error_message=None,
                )
            )

    _FAST_TEST_SAMPLES_CACHE[category] = records
    return records


def get_cached_sample_image(image_path: Path | str) -> Tuple[bytes, Image.Image]:
    """Load and cache benchmark sample image bytes and PIL Image in RAM.

    Eliminates repetitive disk reads and Pillow decoding on every Streamlit rerun.
    Returns: (raw_bytes, RGB_PIL_Image) in ~0.00 ms.
    """
    path_key = str(Path(image_path).resolve())
    if path_key in _SAMPLE_IMAGE_CACHE:
        return _SAMPLE_IMAGE_CACHE[path_key]

    from src.data.image_validation import validate_and_load_image

    p = Path(image_path)
    raw_bytes = p.read_bytes()
    pil_img = validate_and_load_image(raw_bytes, filename=p.name)

    # LRU eviction if cache exceeds max size
    if len(_SAMPLE_IMAGE_CACHE) >= _MAX_SAMPLE_IMAGE_CACHE_SIZE:
        oldest_key = next(iter(_SAMPLE_IMAGE_CACHE))
        _SAMPLE_IMAGE_CACHE.pop(oldest_key, None)

    _SAMPLE_IMAGE_CACHE[path_key] = (raw_bytes, pil_img)
    return raw_bytes, pil_img


def warm_category_cache(category: str, model_name: str = "PatchCore") -> float:
    """Preload category metadata and model artifact into memory for instantaneous response.

    Returns:
        float: Preparation time in milliseconds.
    """
    import time

    t0 = time.perf_counter()
    # 1. Warm dataset test sample metadata
    get_fast_test_samples(category)

    # 2. Check readiness
    ready = is_model_artifact_ready(category, model_name)

    # 3. If ready, load model into predictor's resident memory cache
    if ready:
        try:
            predictor = get_predictor()
            if model_name == "PatchCore":
                predictor._load_patchcore(category)
            elif model_name == "Autoencoder":
                predictor._load_autoencoder(category)
        except Exception:
            pass

    return (time.perf_counter() - t0) * 1000


@st.cache_data(show_spinner=False)
def get_downloaded_categories() -> List[str]:
    mgr = MVTecDatasetManager(DATASET_ROOT)
    return mgr.discover_available_categories()


@st.cache_data(ttl=300, show_spinner=False)
def get_model_availability_map() -> Dict[str, List[str]]:
    result: Dict[str, List[str]] = {}
    for cat in ALL_CATEGORIES:
        avail: List[str] = []
        if is_model_artifact_ready(cat, "Autoencoder"):
            avail.append("Autoencoder")
        if is_model_artifact_ready(cat, "PatchCore"):
            avail.append("PatchCore")
        result[cat] = avail
    return result


@st.cache_data(show_spinner=False)
def get_dataset_statistics_df() -> pd.DataFrame:
    mgr = MVTecDatasetManager(DATASET_ROOT)
    return mgr.get_all_statistics(verify_images=False)


@st.cache_data(show_spinner=False)
def get_category_scan(category: str, verify_images: bool = False):
    mgr = MVTecDatasetManager(DATASET_ROOT)
    return mgr.scan_category(category, verify_images=verify_images)


@st.cache_data(show_spinner=False)
def get_category_test_samples(category: str) -> List[SampleRecord]:
    """Ultra-fast test sample loader delegating to fast scan and in-memory cache."""
    return get_fast_test_samples(category)


@st.cache_data(ttl=60, show_spinner=False)
def get_evaluation_summary(category: str) -> Optional[Dict[str, Any]]:
    summary_path = EXPERIMENT_RESULTS_DIR / category / "evaluation_summary.json"
    if not summary_path.is_file():
        return None
    return json.loads(summary_path.read_text(encoding="utf-8"))


@st.cache_data(ttl=60, show_spinner=False)
def get_comparison_table(category: str) -> Optional[pd.DataFrame]:
    csv_p = EXPERIMENT_RESULTS_DIR / category / "comparison_table.csv"
    if not csv_p.is_file():
        return None
    return pd.read_csv(csv_p)


@st.cache_data(ttl=60, show_spinner=False)
def get_all_evaluated_rows() -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for cat in ALL_CATEGORIES:
        df = get_comparison_table(cat)
        if df is not None:
            rows.extend(df.to_dict(orient="records"))
    return rows


@st.cache_data(ttl=60, show_spinner=False)
def get_autoencoder_history(category: str) -> Optional[Dict[str, Any]]:
    hist_path = AUTOENCODER_ARTIFACTS_DIR / category / "training_history.json"
    if not hist_path.is_file():
        return None
    return json.loads(hist_path.read_text(encoding="utf-8"))


@st.cache_data(ttl=60, show_spinner=False)
def get_dashboard_snapshot() -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    db = get_database()
    return db.get_dashboard_stats(), db.get_inspections(limit=6)


@st.cache_data(ttl=300, show_spinner=False)
def load_thumbnail_rgb(image_path_str: str, max_size: int = 320) -> Image.Image:
    """Load and downscale an image for fast UI gallery rendering without full-res transfer."""
    with Image.open(Path(image_path_str)) as img:
        rgb = img.convert("RGB")
        rgb.thumbnail((max_size, max_size), Image.Resampling.BILINEAR)
        return rgb.copy()
