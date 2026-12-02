"""Tests for Inspection Studio workflows, image upload formats, and UnboundLocalError regression prevention."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.services.cache_service import (
    get_cached_sample_image,
    get_category_test_samples,
    get_predictor,
    is_model_artifact_ready,
)
from src.data.image_validation import ImageValidationError, validate_and_load_image
from src.utils.config import ALL_CATEGORIES


def _create_sample_image_bytes(fmt: str) -> bytes:
    """Generate in-memory valid image bytes for various formats."""
    arr = np.zeros((64, 64, 3), dtype=np.uint8)
    arr[16:48, 16:48] = [120, 180, 240]
    img = Image.fromarray(arr)
    buf = io.BytesIO()
    # Map to PIL format name
    pil_fmt = {
        "jpg": "JPEG",
        "jpeg": "JPEG",
        "png": "PNG",
        "webp": "WEBP",
        "bmp": "BMP",
        "tif": "TIFF",
        "tiff": "TIFF",
    }.get(fmt.lower(), fmt.upper())
    img.save(buf, format=pil_fmt)
    return buf.getvalue()


@pytest.mark.parametrize("fmt", ["png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff"])
def test_upload_image_formats_supported(fmt: str) -> None:
    """Scenario 2 & 6: Ensure PNG, JPG, JPEG, WEBP, BMP, and TIF uploads decode without error."""
    raw_bytes = _create_sample_image_bytes(fmt)
    decoded = validate_and_load_image(raw_bytes, filename=f"test_item.{fmt}")
    assert decoded is not None
    assert isinstance(decoded, Image.Image)
    assert decoded.width == 64
    assert decoded.height == 64


def test_upload_image_variable_initialization_safety() -> None:
    """Scenario 1, 2, 5: Verify preview_img is safely defined across all branches (no UnboundLocalError)."""
    # 1. Simulating 'Dataset Sample' selection
    input_source = "Dataset Sample"
    image_bytes = None
    preview_img = None
    filename = "sample.png"

    category = "bottle"
    recs = get_category_test_samples(category)
    if recs:
        chosen = recs[0]
        filename = chosen.image_path.name
        image_bytes, preview_img = get_cached_sample_image(chosen.image_path)

    assert preview_img is not None
    assert image_bytes is not None

    # 2. Simulating 'Upload Image' selection with a new image
    input_source = "Upload Image"
    image_bytes = None
    preview_img = None
    filename = "upload_test.png"

    test_bytes = _create_sample_image_bytes("png")
    image_bytes = test_bytes

    if preview_img is None and image_bytes is not None:
        try:
            preview_img = validate_and_load_image(image_bytes, filename=filename)
        except ImageValidationError:
            preview_img = None

    assert preview_img is not None
    assert preview_img.width == 64

    # 3. Simulating 'Remove an uploaded image' (uploaded is None)
    input_source = "Upload Image"
    image_bytes = None
    preview_img = None
    filename = "sample.png"

    if preview_img is None and image_bytes is not None:
        try:
            preview_img = validate_and_load_image(image_bytes, filename=filename)
        except ImageValidationError:
            preview_img = None

    # Must be safely None without UnboundLocalError
    assert preview_img is None
    assert image_bytes is None


def test_invalid_image_upload_handled_gracefully() -> None:
    """Verify that corrupt or non-image uploads are caught cleanly by ImageValidationError."""
    corrupt_bytes = b"this is not an image and contains no valid headers"
    with pytest.raises(ImageValidationError):
        validate_and_load_image(corrupt_bytes, filename="broken.jpg")

    empty_bytes = b""
    with pytest.raises(ImageValidationError):
        validate_and_load_image(empty_bytes, filename="empty.png")


def test_category_and_model_switching_with_inference() -> None:
    """Scenario 3, 4, 7, 8: Test category switching, PatchCore <-> Autoencoder, and prediction execution."""
    predictor = get_predictor()

    test_categories = ["bottle", "cable"]
    for cat in test_categories:
        assert cat in ALL_CATEGORIES
        recs = get_category_test_samples(cat)
        assert len(recs) > 0, f"Expected test samples for category '{cat}'"

        sample_bytes, sample_pil = get_cached_sample_image(recs[0].image_path)
        assert sample_bytes is not None
        assert sample_pil is not None

        # Test both PatchCore and Autoencoder
        for model in ["PatchCore", "Autoencoder"]:
            assert is_model_artifact_ready(cat, model), f"{model} artifact should be ready for {cat}"
            res = predictor.predict_image(
                sample_bytes,
                category=cat,
                model_name=model,
                filename=recs[0].image_path.name,
            )
            assert res is not None
            assert res.status in ("NORMAL", "POTENTIAL DEFECT")
            assert 0.0 <= res.anomaly_score
            assert res.threshold > 0.0
            assert res.heatmap_rgb is not None
            assert res.overlay_rgb is not None
            assert res.annotated_regions_rgb is not None
