"""Phase 2 tests: MVTec AD dataset loader, integrity verification, and anti-leakage checks."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from src.data.dataset_loader import MVTecDatasetManager, create_category_sample_grid


def _create_synthetic_mvtec_category(root: Path, category: str = "bottle") -> Path:
    cat_dir = root / category
    (cat_dir / "train" / "good").mkdir(parents=True, exist_ok=True)
    (cat_dir / "test" / "good").mkdir(parents=True, exist_ok=True)
    (cat_dir / "test" / "broken_large").mkdir(parents=True, exist_ok=True)
    (cat_dir / "ground_truth" / "broken_large").mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(0)
    for i in range(6):
        arr = rng.integers(0, 255, size=(64, 64, 3), dtype=np.uint8)
        Image.fromarray(arr).save(cat_dir / "train" / "good" / f"{i:03d}.png")

    for i in range(2):
        arr = rng.integers(0, 255, size=(64, 64, 3), dtype=np.uint8)
        Image.fromarray(arr).save(cat_dir / "test" / "good" / f"{i:03d}.png")

    for i in range(2):
        arr = rng.integers(0, 255, size=(64, 64, 3), dtype=np.uint8)
        Image.fromarray(arr).save(cat_dir / "test" / "broken_large" / f"{i:03d}.png")
        mask = np.zeros((64, 64), dtype=np.uint8)
        mask[16:32, 16:32] = 255
        Image.fromarray(mask).save(cat_dir / "ground_truth" / "broken_large" / f"{i:03d}_mask.png")

    # Corrupted image file that should be flagged gracefully without crashing
    (cat_dir / "test" / "broken_large" / "999_corrupt.png").write_bytes(b"not-a-valid-png")
    return cat_dir


def test_dataset_scan_and_corruption_detection(tmp_path: Path) -> None:
    _create_synthetic_mvtec_category(tmp_path, "bottle")
    manager = MVTecDatasetManager(tmp_path)

    assert manager.discover_available_categories() == ["bottle"]

    records, summary = manager.scan_category("bottle", verify_images=True)
    assert summary.available is True
    assert summary.train_good_count == 6
    assert summary.test_good_count == 2
    assert summary.test_defect_count == 2
    assert summary.defect_types == {"broken_large": 2}
    assert len(summary.corrupted_files) == 1
    assert summary.unique_dimensions == [(64, 64)]

    defect_recs = [r for r in records if r.label == 1 and r.is_valid]
    assert all(r.mask_path is not None and r.mask_path.exists() for r in defect_recs)


def test_train_val_test_no_leakage(tmp_path: Path) -> None:
    _create_synthetic_mvtec_category(tmp_path, "bottle")
    manager = MVTecDatasetManager(tmp_path)

    train_recs, val_recs = manager.get_train_val_split("bottle", val_ratio=0.2, seed=42)
    test_recs = manager.get_test_samples("bottle")

    assert len(train_recs) + len(val_recs) == 6
    leakage = manager.verify_no_data_leakage(train_recs, val_recs, test_recs, check_content_hashes=True)
    assert leakage["passed"] is True
    assert leakage["train_test_path_overlap"] == 0
    assert leakage["non_normal_in_train"] == 0


def test_sample_grid_and_statistics(tmp_path: Path) -> None:
    _create_synthetic_mvtec_category(tmp_path, "bottle")
    manager = MVTecDatasetManager(tmp_path)

    stats = manager.get_all_statistics(verify_images=True)
    bottle_row = stats[stats["category"] == "bottle"].iloc[0]
    assert bool(bottle_row["available"]) is True
    assert int(bottle_row["train_good"]) == 6

    out_fig = tmp_path / "bottle_grid.png"
    saved = create_category_sample_grid(manager, "bottle", out_fig)
    assert saved.exists()
