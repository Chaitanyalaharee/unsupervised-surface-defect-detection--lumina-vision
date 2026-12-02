"""Tests for Object-Category Compatibility Validation and Evaluation Improvements."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.services.cache_service import get_cached_sample_image, get_category_test_samples, get_predictor
from src.inference.compatibility import (
    check_filename_compatibility,
    evaluate_category_compatibility,
)
from src.utils.config import ALL_CATEGORIES


def _create_synthetic_image(color=(120, 180, 240)) -> bytes:
    arr = np.full((128, 128, 3), color, dtype=np.uint8)
    img = Image.fromarray(arr)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_filename_compatibility_heuristics() -> None:
    """Verify filename mismatch detection between selected category and upload names."""
    # Mismatch: USB drive uploaded under bottle
    warn = check_filename_compatibility("usb_flash_drive.png", "bottle")
    assert warn is not None
    assert "usb" in warn.lower()

    # Mismatch: Cable uploaded under bottle
    warn_cable = check_filename_compatibility("cable_test_01.jpg", "bottle")
    assert warn_cable is not None
    assert "cable" in warn_cable.lower()

    # Match: Normal bottle file
    warn_bottle = check_filename_compatibility("bottle_sample_01.png", "bottle")
    assert warn_bottle is None

    # Match: Generic filename
    warn_generic = check_filename_compatibility("IMG_2026.png", "bottle")
    assert warn_generic is None


def test_matching_category_dataset_sample() -> None:
    """Test 1: Genuine category dataset sample is classified as VALID_CATEGORY."""
    predictor = get_predictor()
    recs = get_category_test_samples("bottle")
    assert len(recs) > 0
    sample_bytes, _ = get_cached_sample_image(recs[0].image_path)

    res = predictor.predict_image(
        sample_bytes,
        category="bottle",
        model_name="PatchCore",
        filename=recs[0].image_path.name,
        input_source="Dataset Sample",
    )

    assert res.category == "bottle"
    assert res.model_name == "PatchCore"
    assert res.evaluation_type == "VALID_CATEGORY"
    assert res.is_category_compatible is True
    assert res.status in ("NORMAL", "POTENTIAL DEFECT")
    assert res.anomaly_score >= 0.0
    assert res.threshold > 0.0
    assert res.heatmap_rgb is not None
    assert res.overlay_rgb is not None


def test_mismatched_category_cross_domain_testing() -> None:
    """Test 2: Cross-domain upload (e.g. cable tested as bottle) is classified as CATEGORY MISMATCH.
    
    Verifies:
    - Never interprets category mismatch as confirmed physical damage.
    - Preserves original PatchCore score, threshold, and heatmaps.
    - Labeled as EXPERIMENTAL / CATEGORY MISMATCH.
    """
    predictor = get_predictor()
    cable_recs = get_category_test_samples("cable")
    assert len(cable_recs) > 0
    cable_bytes, _ = get_cached_sample_image(cable_recs[0].image_path)

    # Inspect cable bytes under 'bottle' category
    res = predictor.predict_image(
        cable_bytes,
        category="bottle",
        model_name="PatchCore",
        filename="cable_sample_mismatch.png",
        input_source="Upload Image",
    )

    # 1. Preserved numerical outputs
    assert res.anomaly_score > res.threshold  # Out-of-distribution produces high distance
    assert res.threshold == pytest.approx(0.38237, rel=1e-3)
    assert res.heatmap_rgb is not None
    assert res.overlay_rgb is not None

    # 2. Strict Category Mismatch Classification
    assert res.evaluation_type == "CATEGORY_MISMATCH"
    assert res.is_category_compatible is False
    assert res.status == "EXPERIMENTAL / CATEGORY MISMATCH"
    assert res.is_defective is False  # Never interpreted as confirmed physical damage!
    assert res.compatibility_warning is not None
    assert "category mismatch" in res.compatibility_warning.lower()


def test_unsupported_category_handling() -> None:
    """Test 3: Unsupported category triggers clear warning and EXPERIMENTAL status."""
    dummy_map = np.ones((64, 64), dtype=np.float32) * 0.8
    compat = evaluate_category_compatibility(
        category="smartphone",
        raw_map=dummy_map,
        anomaly_score=0.85,
        threshold=0.40,
        val_stats={},
        model_name="PatchCore",
        input_source="Upload Image",
        filename="phone.jpg",
    )
    assert compat.is_supported is False
    assert compat.is_compatible is False
    assert compat.evaluation_type == "UNSUPPORTED_CATEGORY"
    assert compat.status_label == "EXPERIMENTAL / UNSUPPORTED CATEGORY"
    assert "not a calibrated mvtec ad benchmark domain" in compat.warning_message.lower()


def test_usb_flash_drive_scenario_on_bottle() -> None:
    """Test 4: Specific user scenario - USB flash drive image evaluated on Bottle model."""
    predictor = get_predictor()
    usb_bytes = _create_synthetic_image(color=(30, 30, 40))

    res = predictor.predict_image(
        usb_bytes,
        category="bottle",
        model_name="PatchCore",
        filename="usb_flash_drive.png",
        input_source="Upload Image",
    )

    # Must be categorized as EXPERIMENTAL / CATEGORY MISMATCH, not confirmed defect
    assert res.status == "EXPERIMENTAL / CATEGORY MISMATCH"
    assert res.is_defective is False
    assert res.is_category_compatible is False
    assert res.compatibility_warning is not None
    assert "usb" in res.compatibility_warning.lower() or "category mismatch" in res.compatibility_warning.lower()
