"""Training / memory-bank construction pipeline for PatchCore-style anomaly detection."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import torch
from torch.utils.data import DataLoader

from src.data.dataset_loader import MVTecDatasetManager
from src.data.preprocessing import ImagePreprocessor, MVTecTorchDataset
from src.inference.anomaly_maps import smooth_anomaly_map
from src.models.patchcore import PatchCoreConfig, PatchCoreDetector
from src.training.calibration import calibrate_threshold_from_validation
from src.utils.config import DATASET_ROOT, PATCHCORE_ARTIFACTS_DIR
from src.utils.logger import get_logger
from src.utils.seed import set_global_seed

logger = get_logger(__name__)


def train_patchcore(
    category: str = "bottle",
    dataset_root: Path = DATASET_ROOT,
    output_root: Path = PATCHCORE_ARTIFACTS_DIR,
    backbone_name: str = "resnet18",
    image_size: int = 256,
    batch_size: int = 16,
    coreset_sampling_ratio: float = 0.15,
    max_memory_patches: int = 4000,
    val_ratio: float = 0.15,
    seed: int = 42,
    pretrained: bool = True,
) -> Dict[str, Any]:
    """Build normal-only PatchCore memory bank and calibrate validation threshold."""
    set_global_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    cat_out = Path(output_root) / category
    cat_out.mkdir(parents=True, exist_ok=True)

    manager = MVTecDatasetManager(dataset_root)
    train_records, val_records = manager.get_train_val_split(
        category=category, val_ratio=val_ratio, seed=seed, verify_images=True
    )
    test_records = manager.get_test_samples(category=category, verify_images=False)
    leakage_report = manager.verify_no_data_leakage(train_records, val_records, test_records)
    if not leakage_report["passed"]:
        raise RuntimeError(f"Data leakage check failed: {leakage_report}")

    preprocessor = ImagePreprocessor(image_size=image_size, normalization="imagenet")
    train_ds = MVTecTorchDataset(train_records, preprocessor=preprocessor, augmentor=None)
    val_ds = MVTecTorchDataset(val_records, preprocessor=preprocessor, augmentor=None)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    config = PatchCoreConfig(
        category=category,
        backbone_name=backbone_name,
        pretrained_backbone=pretrained,
        image_size=image_size,
        coreset_sampling_ratio=coreset_sampling_ratio,
        max_memory_patches=max_memory_patches,
    )
    detector = PatchCoreDetector(config=config, pretrained=pretrained, device=device)

    t0 = time.perf_counter()
    fit_stats = detector.fit(train_loader, seed=seed)

    val_maps_list: List[np.ndarray] = []
    val_scores_list: List[np.ndarray] = []
    for batch in val_loader:
        raw_maps, img_scores = detector.predict_batch(batch["image"])
        for rm in raw_maps:
            val_maps_list.append(smooth_anomaly_map(rm, sigma=4.0))
        val_scores_list.append(img_scores)

    val_maps = np.stack(val_maps_list, axis=0)
    val_scores = np.concatenate(val_scores_list, axis=0)
    calibration = calibrate_threshold_from_validation(val_scores, val_maps=val_maps, k_std=3.0)

    detector.threshold = calibration["threshold"]
    detector.val_score_stats = calibration
    elapsed_sec = time.perf_counter() - t0

    extra_meta = {
        "model_name": "PatchCore",
        "category": category,
        "device": str(device),
        "fit_stats": fit_stats,
        "training_params": {
            "backbone_name": backbone_name,
            "image_size": image_size,
            "coreset_sampling_ratio": coreset_sampling_ratio,
            "max_memory_patches": max_memory_patches,
            "val_ratio": val_ratio,
            "seed": seed,
            "train_samples": len(train_records),
            "val_samples": len(val_records),
            "build_seconds": round(elapsed_sec, 2),
        },
        "calibration": calibration,
        "leakage_check": leakage_report,
    }
    detector.save(cat_out, metadata=extra_meta)
    logger.info(
        "PatchCore memory bank built for '%s': %s patches | backend=%s | threshold=%.6f",
        category,
        fit_stats["memory_bank_patches"],
        fit_stats["search_backend"],
        calibration["threshold"],
    )
    return json.loads((cat_out / "metadata.json").read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Build PatchCore-style normal memory bank on MVTec AD.")
    parser.add_argument("--category", default="bottle")
    parser.add_argument("--backbone", default="resnet18")
    parser.add_argument("--image-size", type=int, default=256)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--coreset-ratio", type=float, default=0.15)
    parser.add_argument("--max-patches", type=int, default=4000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    train_patchcore(
        category=args.category,
        backbone_name=args.backbone,
        image_size=args.image_size,
        batch_size=args.batch_size,
        coreset_sampling_ratio=args.coreset_ratio,
        max_memory_patches=args.max_patches,
        seed=args.seed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
