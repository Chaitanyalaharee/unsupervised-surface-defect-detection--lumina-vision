"""Phase 3 tests: preprocessing, validation, PyTorch dataset, and category-aware augmentation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import torch
from PIL import Image

from src.data.augmentation import CategoryAwareAugmentor, save_augmentation_comparison
from src.data.dataset_loader import SampleRecord
from src.data.preprocessing import (
    ImagePreprocessor,
    ImageValidationError,
    MVTecTorchDataset,
    validate_and_load_image,
)


def test_validate_and_load_image_errors(tmp_path: Path) -> None:
    bad_ext = tmp_path / "test.txt"
    bad_ext.write_text("hello")
    with pytest.raises(ImageValidationError):
        validate_and_load_image(bad_ext)

    corrupt_png = tmp_path / "corrupt.png"
    corrupt_png.write_bytes(b"not_an_image")
    with pytest.raises(ImageValidationError):
        validate_and_load_image(corrupt_png)

    tiny_png = tmp_path / "tiny.png"
    Image.fromarray(np.zeros((8, 8, 3), dtype=np.uint8)).save(tiny_png)
    with pytest.raises(ImageValidationError):
        validate_and_load_image(tiny_png)


def test_preprocessor_shapes_and_modes(tmp_path: Path) -> None:
    img_path = tmp_path / "sample.png"
    arr = np.full((120, 160, 3), 128, dtype=np.uint8)
    Image.fromarray(arr).save(img_path)

    unit_prep = ImagePreprocessor(image_size=256, normalization="unit")
    unit_t = unit_prep.preprocess_path(img_path)
    assert unit_t.shape == (3, 256, 256)
    assert 0.0 <= float(unit_t.min()) <= float(unit_t.max()) <= 1.0

    imgnet_prep = ImagePreprocessor(image_size=224, normalization="imagenet")
    imgnet_t = imgnet_prep.preprocess_path(img_path)
    assert imgnet_t.shape == (3, 224, 224)

    roundtrip = imgnet_prep.tensor_to_uint8(imgnet_t)
    assert roundtrip.shape == (224, 224, 3)
    assert roundtrip.dtype == np.uint8


def test_category_augmentation_policy_and_dataset(tmp_path: Path) -> None:
    img_path = tmp_path / "bottle.png"
    arr = np.random.default_rng(1).integers(0, 255, size=(128, 128, 3), dtype=np.uint8)
    Image.fromarray(arr).save(img_path)

    # Transistor disables flips to preserve lead orientation
    transistor_aug = CategoryAwareAugmentor("transistor", enabled=True)
    assert transistor_aug.policy.allow_horizontal_flip is False
    assert transistor_aug.policy.allow_vertical_flip is False

    # Bottle allows flips
    bottle_aug = CategoryAwareAugmentor("bottle", enabled=True)
    assert bottle_aug.policy.allow_horizontal_flip is True

    prep = ImagePreprocessor(image_size=128, normalization="unit")
    recs = [
        SampleRecord(
            category="bottle",
            split="train",
            label=0,
            defect_type="good",
            image_path=img_path,
            mask_path=None,
        )
    ]
    ds = MVTecTorchDataset(recs, preprocessor=prep, augmentor=bottle_aug)
    sample = ds[0]
    assert isinstance(sample["image"], torch.Tensor)
    assert sample["image"].shape == (3, 128, 128)
    assert sample["mask"].shape == (128, 128)

    vis_path = save_augmentation_comparison(img_path, "bottle", tmp_path / "aug_vis.png", num_variants=3)
    assert vis_path.exists()
