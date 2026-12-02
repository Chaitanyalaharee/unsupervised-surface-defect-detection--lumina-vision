"""MVTec AD dataset discovery, integrity checking, anti-leakage splitting, and statistics."""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from PIL import Image

from src.utils.config import (
    ALL_CATEGORIES,
    DATASET_ROOT,
    OBJECT_CATEGORIES,
    SUPPORTED_IMAGE_EXTENSIONS,
    TEXTURE_CATEGORIES,
)


@dataclass
class SampleRecord:
    """Metadata for a single MVTec AD image and optional ground-truth mask."""

    category: str
    split: str  # "train" | "val" | "test"
    label: int  # 0 = normal, 1 = defective
    defect_type: str
    image_path: Path
    mask_path: Optional[Path] = None
    width: Optional[int] = None
    height: Optional[int] = None
    is_valid: bool = True
    error_message: Optional[str] = None


@dataclass
class CategorySummary:
    """Aggregated integrity and count statistics for an MVTec AD category."""

    category: str
    category_type: str
    available: bool
    train_good_count: int = 0
    test_good_count: int = 0
    test_defect_count: int = 0
    defect_types: Dict[str, int] = field(default_factory=dict)
    missing_masks_count: int = 0
    corrupted_files: List[str] = field(default_factory=list)
    unique_dimensions: List[Tuple[int, int]] = field(default_factory=list)


def _is_image_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS


def _inspect_image(path: Path) -> Tuple[bool, Optional[int], Optional[int], Optional[str]]:
    """Verify image integrity without modifying the file on disk."""
    try:
        if path.stat().st_size == 0:
            return False, None, None, "Zero-byte file"
        with Image.open(path) as img:
            img.verify()
        with Image.open(path) as img:
            width, height = img.size
        return True, width, height, None
    except Exception as exc:  # noqa: BLE001
        return False, None, None, str(exc)


def _find_mask_path(ground_truth_dir: Path, defect_type: str, image_path: Path) -> Optional[Path]:
    """Locate the corresponding ground-truth mask for a defective test image."""
    defect_gt_dir = ground_truth_dir / defect_type
    if not defect_gt_dir.is_dir():
        return None
    expected_stem = f"{image_path.stem}_mask"
    for ext in SUPPORTED_IMAGE_EXTENSIONS:
        candidate = defect_gt_dir / f"{expected_stem}{ext}"
        if candidate.is_file():
            return candidate
    # Fallback: match stem directly if named identically
    for ext in SUPPORTED_IMAGE_EXTENSIONS:
        candidate = defect_gt_dir / f"{image_path.stem}{ext}"
        if candidate.is_file():
            return candidate
    return None


class MVTecDatasetManager:
    """Read-only manager for MVTec Anomaly Detection dataset structure."""

    def __init__(self, dataset_root: Path | str = DATASET_ROOT) -> None:
        self.dataset_root = Path(dataset_root)

    def discover_available_categories(self) -> List[str]:
        """Return MVTec AD categories present with a valid train/good directory."""
        if not self.dataset_root.is_dir():
            return []
        available: List[str] = []
        for cat in ALL_CATEGORIES:
            if (self.dataset_root / cat / "train" / "good").is_dir():
                available.append(cat)
        # Include any non-standard category folder that follows MVTec structure
        for entry in sorted(self.dataset_root.iterdir()):
            if entry.is_dir() and entry.name not in available and (entry / "train" / "good").is_dir():
                available.append(entry.name)
        return available

    @staticmethod
    def get_category_type(category: str) -> str:
        if category in OBJECT_CATEGORIES:
            return "object"
        if category in TEXTURE_CATEGORIES:
            return "texture"
        return "custom"

    def scan_category(
        self,
        category: str,
        verify_images: bool = True,
    ) -> Tuple[List[SampleRecord], CategorySummary]:
        """Scan train, test, and ground_truth directories for a category."""
        cat_dir = self.dataset_root / category
        cat_type = self.get_category_type(category)
        summary = CategorySummary(
            category=category,
            category_type=cat_type,
            available=(cat_dir / "train" / "good").is_dir(),
        )
        records: List[SampleRecord] = []
        if not summary.available:
            return records, summary

        dims_set = set()

        # 1. Normal training images: train/good
        train_good_dir = cat_dir / "train" / "good"
        for img_path in sorted(p for p in train_good_dir.iterdir() if _is_image_file(p)):
            is_valid, width, height, err = _inspect_image(img_path) if verify_images else (True, None, None, None)
            if not is_valid:
                summary.corrupted_files.append(str(img_path))
            elif width and height:
                dims_set.add((width, height))
            records.append(
                SampleRecord(
                    category=category,
                    split="train",
                    label=0,
                    defect_type="good",
                    image_path=img_path,
                    mask_path=None,
                    width=width,
                    height=height,
                    is_valid=is_valid,
                    error_message=err,
                )
            )
            if is_valid:
                summary.train_good_count += 1

        # 2. Testing images: test/good and test/<defect_type>
        test_dir = cat_dir / "test"
        gt_dir = cat_dir / "ground_truth"
        if test_dir.is_dir():
            for subdir in sorted(d for d in test_dir.iterdir() if d.is_dir()):
                defect_name = subdir.name
                is_good = defect_name == "good"
                label = 0 if is_good else 1
                defect_valid_count = 0

                for img_path in sorted(p for p in subdir.iterdir() if _is_image_file(p)):
                    is_valid, width, height, err = (
                        _inspect_image(img_path) if verify_images else (True, None, None, None)
                    )
                    mask_path: Optional[Path] = None
                    if not is_good:
                        mask_path = _find_mask_path(gt_dir, defect_name, img_path)
                        if mask_path is None:
                            summary.missing_masks_count += 1
                        elif verify_images:
                            mask_ok, _, _, mask_err = _inspect_image(mask_path)
                            if not mask_ok:
                                summary.corrupted_files.append(f"{mask_path} ({mask_err})")
                                mask_path = None

                    if not is_valid:
                        summary.corrupted_files.append(str(img_path))
                    elif width and height:
                        dims_set.add((width, height))

                    records.append(
                        SampleRecord(
                            category=category,
                            split="test",
                            label=label,
                            defect_type=defect_name,
                            image_path=img_path,
                            mask_path=mask_path,
                            width=width,
                            height=height,
                            is_valid=is_valid,
                            error_message=err,
                        )
                    )
                    if is_valid:
                        defect_valid_count += 1

                if is_good:
                    summary.test_good_count += defect_valid_count
                else:
                    summary.test_defect_count += defect_valid_count
                    summary.defect_types[defect_name] = defect_valid_count

        summary.unique_dimensions = sorted(dims_set)
        return records, summary

    def get_train_val_split(
        self,
        category: str,
        val_ratio: float = 0.15,
        seed: int = 42,
        verify_images: bool = True,
    ) -> Tuple[List[SampleRecord], List[SampleRecord]]:
        """Create deterministic train/validation split strictly from train/good images."""
        if not 0.0 < val_ratio < 0.5:
            raise ValueError("val_ratio must be in (0.0, 0.5).")

        records, summary = self.scan_category(category, verify_images=verify_images)
        if not summary.available:
            raise FileNotFoundError(
                f"Category '{category}' not found under '{self.dataset_root}'. "
                "Please download MVTec AD and extract it into dataset/mvtec_ad/."
            )

        train_good = [r for r in records if r.split == "train" and r.is_valid and r.label == 0]
        if len(train_good) < 2:
            raise ValueError(f"Category '{category}' has insufficient valid training images ({len(train_good)}).")

        indices = list(range(len(train_good)))
        rng = random.Random(seed)
        rng.shuffle(indices)

        val_count = max(1, int(round(len(train_good) * val_ratio)))
        val_indices = set(indices[:val_count])

        train_records: List[SampleRecord] = []
        val_records: List[SampleRecord] = []
        for idx, rec in enumerate(train_good):
            target_split = "val" if idx in val_indices else "train"
            updated = SampleRecord(
                category=rec.category,
                split=target_split,
                label=0,
                defect_type=rec.defect_type,
                image_path=rec.image_path,
                mask_path=None,
                width=rec.width,
                height=rec.height,
                is_valid=rec.is_valid,
                error_message=rec.error_message,
            )
            if target_split == "val":
                val_records.append(updated)
            else:
                train_records.append(updated)

        return train_records, val_records

    def get_test_samples(self, category: str, verify_images: bool = True) -> List[SampleRecord]:
        """Return valid test samples (normal and defective) for a category."""
        records, summary = self.scan_category(category, verify_images=verify_images)
        if not summary.available:
            raise FileNotFoundError(
                f"Category '{category}' not found under '{self.dataset_root}'."
            )
        return [r for r in records if r.split == "test" and r.is_valid]

    @staticmethod
    def verify_no_data_leakage(
        train_records: Sequence[SampleRecord],
        val_records: Sequence[SampleRecord],
        test_records: Sequence[SampleRecord],
        check_content_hashes: bool = False,
    ) -> Dict[str, Any]:
        """Verify strict separation across train, validation, and test splits."""
        train_paths = {r.image_path.resolve() for r in train_records}
        val_paths = {r.image_path.resolve() for r in val_records}
        test_paths = {r.image_path.resolve() for r in test_records}

        train_val_overlap = train_paths & val_paths
        train_test_overlap = train_paths & test_paths
        val_test_overlap = val_paths & test_paths

        non_normal_in_train = [str(r.image_path) for r in train_records if r.label != 0 or r.defect_type != "good"]
        non_normal_in_val = [str(r.image_path) for r in val_records if r.label != 0 or r.defect_type != "good"]
        test_dirs_in_train = [str(r.image_path) for r in train_records if "test" in r.image_path.parts]

        hash_overlap_count = 0
        if check_content_hashes:
            def _sha256(path: Path) -> str:
                return hashlib.sha256(path.read_bytes()).hexdigest()

            train_hashes = {_sha256(p) for p in train_paths}
            test_hashes = {_sha256(p) for p in test_paths}
            hash_overlap_count = len(train_hashes & test_hashes)

        passed = (
            len(train_val_overlap) == 0
            and len(train_test_overlap) == 0
            and len(val_test_overlap) == 0
            and len(non_normal_in_train) == 0
            and len(non_normal_in_val) == 0
            and len(test_dirs_in_train) == 0
            and hash_overlap_count == 0
        )

        return {
            "passed": passed,
            "train_count": len(train_records),
            "val_count": len(val_records),
            "test_count": len(test_records),
            "train_val_path_overlap": len(train_val_overlap),
            "train_test_path_overlap": len(train_test_overlap),
            "val_test_path_overlap": len(val_test_overlap),
            "non_normal_in_train": len(non_normal_in_train),
            "non_normal_in_val": len(non_normal_in_val),
            "test_dirs_in_train": len(test_dirs_in_train),
            "content_hash_overlap": hash_overlap_count,
        }

    def get_all_statistics(self, verify_images: bool = False) -> pd.DataFrame:
        """Return a summary DataFrame across all 15 standard MVTec AD categories."""
        rows: List[Dict[str, Any]] = []
        categories = list(ALL_CATEGORIES)
        for extra in self.discover_available_categories():
            if extra not in categories:
                categories.append(extra)

        for cat in categories:
            _, summary = self.scan_category(cat, verify_images=verify_images)
            rows.append(
                {
                    "category": summary.category,
                    "type": summary.category_type,
                    "available": summary.available,
                    "train_good": summary.train_good_count,
                    "test_good": summary.test_good_count,
                    "test_defect": summary.test_defect_count,
                    "defect_classes": len(summary.defect_types),
                    "defect_breakdown": ", ".join(f"{k}:{v}" for k, v in summary.defect_types.items()) or "-",
                    "missing_masks": summary.missing_masks_count,
                    "corrupted_files": len(summary.corrupted_files),
                    "dimensions": ", ".join(f"{w}x{h}" for w, h in summary.unique_dimensions) or "-",
                }
            )
        return pd.DataFrame(rows)


def create_category_sample_grid(
    dataset_manager: MVTecDatasetManager,
    category: str,
    output_path: Path,
    max_defects: int = 3,
) -> Path:
    """Save a representative figure with normal train, normal test, and defective samples + masks."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    records, summary = dataset_manager.scan_category(category, verify_images=True)
    if not summary.available:
        raise FileNotFoundError(f"Category '{category}' is not available under {dataset_manager.dataset_root}")

    train_good = [r for r in records if r.split == "train" and r.is_valid]
    test_good = [r for r in records if r.split == "test" and r.label == 0 and r.is_valid]
    defect_samples: List[SampleRecord] = []
    seen_types = set()
    for r in records:
        if r.split == "test" and r.label == 1 and r.is_valid and r.defect_type not in seen_types:
            defect_samples.append(r)
            seen_types.add(r.defect_type)
        if len(defect_samples) >= max_defects:
            break

    panels: List[Tuple[str, np.ndarray]] = []
    if train_good:
        panels.append(("Train: good", np.array(Image.open(train_good[0].image_path).convert("RGB"))))
    if test_good:
        panels.append(("Test: good", np.array(Image.open(test_good[0].image_path).convert("RGB"))))
    for rec in defect_samples:
        img_arr = np.array(Image.open(rec.image_path).convert("RGB"))
        panels.append((f"Test: {rec.defect_type}", img_arr))
        if rec.mask_path and rec.mask_path.is_file():
            mask_arr = np.array(Image.open(rec.mask_path).convert("L"))
            panels.append((f"GT Mask: {rec.defect_type}", mask_arr))

    cols = len(panels)
    fig, axes = plt.subplots(1, cols, figsize=(3.6 * cols, 3.8))
    if cols == 1:
        axes = [axes]
    for ax, (title, arr) in zip(axes, panels):
        if arr.ndim == 2:
            ax.imshow(arr, cmap="gray")
        else:
            ax.imshow(arr)
        ax.set_title(title, fontsize=10)
        ax.axis("off")

    fig.suptitle(f"MVTec AD — Category: {category}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return output_path
