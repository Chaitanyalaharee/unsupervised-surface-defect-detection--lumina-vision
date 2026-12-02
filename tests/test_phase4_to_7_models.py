"""Phases 4-7 tests: Autoencoder, PatchCore, inference, anomaly maps, and metrics."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.utils.data import DataLoader

from src.data.dataset_loader import MVTecDatasetManager
from src.data.preprocessing import ImagePreprocessor, MVTecTorchDataset
from src.evaluation.metrics import compute_image_level_metrics, compute_pixel_level_auroc
from src.inference.anomaly_maps import (
    extract_suspicious_regions,
    normalize_anomaly_map,
    overlay_heatmap_on_image,
    render_heatmap_rgb,
    smooth_anomaly_map,
)
from src.inference.predictor import AnomalyPredictor, ModelArtifactUnavailableError
from src.models.autoencoder import AutoencoderConfig, ConvolutionalAutoencoder
from src.models.feature_extractor import MultiScaleFeatureExtractor
from src.models.patchcore import PatchCoreConfig, PatchCoreDetector
from src.training.train_autoencoder import train_autoencoder
from src.training.train_patchcore import train_patchcore


def _build_tiny_mvtec(root: Path, category: str = "bottle") -> None:
    cat = root / category
    (cat / "train" / "good").mkdir(parents=True, exist_ok=True)
    (cat / "test" / "good").mkdir(parents=True, exist_ok=True)
    (cat / "test" / "broken_large").mkdir(parents=True, exist_ok=True)
    (cat / "ground_truth" / "broken_large").mkdir(parents=True, exist_ok=True)

    # Normal pattern: dark circle on uniform gray background
    base = np.full((64, 64, 3), 90, dtype=np.uint8)
    base[20:44, 20:44] = [140, 140, 140]

    rng = np.random.default_rng(7)
    for i in range(6):
        noise = rng.integers(-3, 4, size=(64, 64, 3))
        img = np.clip(base.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        Image.fromarray(img).save(cat / "train" / "good" / f"{i:03d}.png")

    for i in range(2):
        noise = rng.integers(-3, 4, size=(64, 64, 3))
        img = np.clip(base.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        Image.fromarray(img).save(cat / "test" / "good" / f"{i:03d}.png")

    for i in range(2):
        defect = base.copy()
        defect[26:38, 26:38] = [250, 20, 20]
        Image.fromarray(defect).save(cat / "test" / "broken_large" / f"{i:03d}.png")
        mask = np.zeros((64, 64), dtype=np.uint8)
        mask[26:38, 26:38] = 255
        Image.fromarray(mask).save(cat / "ground_truth" / "broken_large" / f"{i:03d}_mask.png")


def test_autoencoder_dimensions_and_training(tmp_path: Path) -> None:
    cfg = AutoencoderConfig(category="bottle", image_size=64, base_channels=16, latent_channels=32)
    model = ConvolutionalAutoencoder(cfg)
    x = torch.rand(2, 3, 64, 64)
    recon, latent = model(x)
    assert recon.shape == x.shape
    recon_det = recon.detach()
    assert 0.0 <= float(recon_det.min()) <= float(recon_det.max()) <= 1.0
    assert latent.ndim == 4

    ds_root = tmp_path / "mvtec"
    ae_out = tmp_path / "ae_artifacts"
    _build_tiny_mvtec(ds_root, "bottle")

    meta = train_autoencoder(
        category="bottle",
        dataset_root=ds_root,
        output_root=ae_out,
        epochs=2,
        batch_size=2,
        image_size=64,
        base_channels=16,
        latent_channels=32,
        use_augmentation=False,
        seed=42,
    )
    assert (ae_out / "bottle" / "best_model.pt").is_file()
    assert (ae_out / "bottle" / "metadata.json").is_file()
    assert meta["leakage_check"]["passed"] is True

    predictor = AnomalyPredictor(autoencoder_dir=ae_out, patchcore_dir=tmp_path / "pc_empty")
    defect_img = ds_root / "bottle" / "test" / "broken_large" / "000.png"
    res = predictor.predict_image(defect_img, category="bottle", model_name="Autoencoder")
    assert res.reconstructed_rgb is not None
    assert res.reconstructed_rgb.shape == (64, 64, 3)
    assert res.status in {"NORMAL", "POTENTIAL DEFECT"}


def test_patchcore_feature_extraction_and_pipeline(tmp_path: Path) -> None:
    extractor = MultiScaleFeatureExtractor(backbone_name="resnet18", pretrained=False)
    x = torch.randn(2, 3, 64, 64)
    patches, grid = extractor(x)
    assert patches.ndim == 3
    assert patches.shape[0] == 2
    assert patches.shape[1] == grid[0] * grid[1]
    assert patches.shape[2] == 384  # ResNet18 layer2 (128) + layer3 (256)

    ds_root = tmp_path / "mvtec"
    pc_out = tmp_path / "pc_artifacts"
    _build_tiny_mvtec(ds_root, "bottle")

    meta = train_patchcore(
        category="bottle",
        dataset_root=ds_root,
        output_root=pc_out,
        image_size=64,
        batch_size=2,
        coreset_sampling_ratio=0.5,
        pretrained=False,
        seed=42,
    )
    assert (pc_out / "bottle" / "memory_bank.npy").is_file()
    assert meta["metadata"]["fit_stats"]["memory_bank_patches"] > 0

    reloaded = PatchCoreDetector.load(pc_out / "bottle", pretrained_backbone=False)
    prep = ImagePreprocessor(image_size=64, normalization="imagenet")
    manager = MVTecDatasetManager(ds_root)
    test_recs = manager.get_test_samples("bottle", verify_images=False)
    test_ds = MVTecTorchDataset(test_recs, preprocessor=prep)
    loader = DataLoader(test_ds, batch_size=2, shuffle=False)
    batch = next(iter(loader))
    raw_maps, scores = reloaded.predict_batch(batch["image"])
    assert raw_maps.shape == (2, 64, 64)
    assert scores.shape == (2,)


def test_anomaly_map_rendering_and_metrics(tmp_path: Path) -> None:
    raw = np.zeros((64, 64), dtype=np.float32)
    raw[20:36, 20:36] = 2.0
    smoothed = smooth_anomaly_map(raw, sigma=2.0)
    norm = normalize_anomaly_map(smoothed)
    assert 0.0 <= float(norm.min()) <= float(norm.max()) <= 1.0

    rgb = np.full((64, 64, 3), 100, dtype=np.uint8)
    heat = render_heatmap_rgb(norm)
    overlay = overlay_heatmap_on_image(rgb, heat, norm)
    annotated, regions = extract_suspicious_regions(rgb, norm, region_threshold=0.5)
    assert overlay.shape == (64, 64, 3)
    assert annotated.shape == (64, 64, 3)
    assert len(regions) >= 1

    img_metrics = compute_image_level_metrics([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9], threshold=0.5)
    assert img_metrics["roc_auc"] == 1.0
    assert img_metrics["f1_score"] == 1.0

    gt_masks = [np.zeros((64, 64), dtype=np.uint8), (raw > 1.0).astype(np.uint8)]
    pred_maps = [np.zeros((64, 64), dtype=np.float32), norm]
    pix_auc = compute_pixel_level_auroc(gt_masks, pred_maps)
    assert pix_auc is not None and pix_auc > 0.95

    predictor = AnomalyPredictor(autoencoder_dir=tmp_path / "missing", patchcore_dir=tmp_path / "missing")
    try:
        predictor.predict_image(
            Image.fromarray(rgb), category="zipper", model_name="PatchCore"
        )
        assert False, "Expected ModelArtifactUnavailableError"
    except ModelArtifactUnavailableError:
        pass
