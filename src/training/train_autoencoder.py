"""Training pipeline for the PyTorch Convolutional Autoencoder."""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

_mpl_dir = Path(__file__).resolve().parents[2] / ".cache" / "matplotlib"
_mpl_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_mpl_dir))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from torch.utils.data import DataLoader

from src.data.augmentation import CategoryAwareAugmentor
from src.data.dataset_loader import MVTecDatasetManager
from src.data.preprocessing import ImagePreprocessor, MVTecTorchDataset
from src.inference.anomaly_maps import smooth_anomaly_map
from src.models.autoencoder import (
    AutoencoderConfig,
    ConvolutionalAutoencoder,
    compute_pixel_error_map,
    compute_reconstruction_loss,
)
from src.training.calibration import calibrate_threshold_from_validation
from src.utils.config import AUTOENCODER_ARTIFACTS_DIR, DATASET_ROOT
from src.utils.logger import get_logger
from src.utils.seed import set_global_seed

logger = get_logger(__name__)


def compute_autoencoder_image_scores(
    pixel_maps: np.ndarray,
    top_k_fraction: float = 0.01,
) -> np.ndarray:
    """Aggregate (B, H, W) smoothed anomaly maps into image-level scores via top-k% mean."""
    scores: List[float] = []
    for m in pixel_maps:
        flat = np.sort(m.ravel())
        k = max(1, int(round(flat.size * top_k_fraction)))
        scores.append(float(flat[-k:].mean()))
    return np.asarray(scores, dtype=np.float64)


def _plot_training_curves(history: Dict[str, List[float]], output_path: Path, category: str) -> None:
    epochs = list(range(1, len(history["train_loss"]) + 1))
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.plot(epochs, history["train_loss"], label="Train Loss (Normal)", marker="o", linewidth=2)
    ax.plot(epochs, history["val_loss"], label="Validation Loss (Normal)", marker="s", linewidth=2)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Reconstruction Loss")
    ax.set_title(f"Convolutional Autoencoder Loss — {category}")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def train_autoencoder(
    category: str = "bottle",
    dataset_root: Path = DATASET_ROOT,
    output_root: Path = AUTOENCODER_ARTIFACTS_DIR,
    epochs: int = 30,
    batch_size: int = 16,
    image_size: int = 256,
    learning_rate: float = 1e-3,
    patience: int = 8,
    val_ratio: float = 0.15,
    use_augmentation: bool = True,
    loss_type: str = "mse_l1",
    base_channels: int = 32,
    latent_channels: int = 128,
    seed: int = 42,
    resume: bool = False,
) -> Dict[str, Any]:
    """Train Convolutional Autoencoder on normal images only and calibrate validation threshold."""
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

    preprocessor = ImagePreprocessor(image_size=image_size, normalization="unit")
    augmentor = CategoryAwareAugmentor(category=category, enabled=use_augmentation)

    train_ds = MVTecTorchDataset(train_records, preprocessor=preprocessor, augmentor=augmentor, cache_images=True)
    val_ds = MVTecTorchDataset(val_records, preprocessor=preprocessor, augmentor=None, cache_images=True)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    config = AutoencoderConfig(
        category=category,
        image_size=image_size,
        base_channels=base_channels,
        latent_channels=latent_channels,
        loss_type=loss_type,
    )
    model = ConvolutionalAutoencoder(config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="min", factor=0.5, patience=3)

    history: Dict[str, List[float]] = {"train_loss": [], "val_loss": [], "lr": []}
    start_epoch = 0
    best_val_loss = float("inf")
    epochs_no_improve = 0

    last_ckpt_path = cat_out / "last_checkpoint.pt"
    best_ckpt_path = cat_out / "best_model.pt"

    if resume and last_ckpt_path.is_file():
        ckpt = torch.load(last_ckpt_path, map_location=device, weights_only=False)
        model.load_state_dict(ckpt["model_state_dict"])
        optimizer.load_state_dict(ckpt["optimizer_state_dict"])
        start_epoch = int(ckpt["epoch"]) + 1
        best_val_loss = float(ckpt.get("best_val_loss", best_val_loss))
        history = ckpt.get("history", history)
        logger.info("Resuming Autoencoder training for '%s' from epoch %d", category, start_epoch + 1)

    t0 = time.perf_counter()
    for epoch in range(start_epoch, epochs):
        model.train()
        train_losses: List[float] = []
        for batch in train_loader:
            imgs = batch["image"].to(device)
            optimizer.zero_grad()
            recon, _ = model(imgs)
            loss = compute_reconstruction_loss(imgs, recon, loss_type=config.loss_type)
            loss.backward()
            optimizer.step()
            train_losses.append(float(loss.item()))

        model.eval()
        val_losses: List[float] = []
        with torch.no_grad():
            for batch in val_loader:
                imgs = batch["image"].to(device)
                recon, _ = model(imgs)
                v_loss = compute_reconstruction_loss(imgs, recon, loss_type=config.loss_type)
                val_losses.append(float(v_loss.item()))

        mean_train = float(np.mean(train_losses))
        mean_val = float(np.mean(val_losses))
        current_lr = float(optimizer.param_groups[0]["lr"])
        history["train_loss"].append(mean_train)
        history["val_loss"].append(mean_val)
        history["lr"].append(current_lr)

        scheduler.step(mean_val)
        logger.info(
            "[%s] Epoch %d/%d | train_loss=%.6f | val_loss=%.6f | lr=%.2e",
            category,
            epoch + 1,
            epochs,
            mean_train,
            mean_val,
            current_lr,
        )

        if mean_val < best_val_loss:
            best_val_loss = mean_val
            epochs_no_improve = 0
            torch.save(
                {
                    "epoch": epoch,
                    "model_state_dict": model.state_dict(),
                    "config": config.to_dict(),
                    "best_val_loss": best_val_loss,
                },
                best_ckpt_path,
            )
        else:
            epochs_no_improve += 1

        torch.save(
            {
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "best_val_loss": best_val_loss,
                "history": history,
                "config": config.to_dict(),
            },
            last_ckpt_path,
        )

        if epochs_no_improve >= patience:
            logger.info("Early stopping triggered after %d epochs without validation improvement.", patience)
            break

    elapsed_sec = time.perf_counter() - t0

    # Reload best weights to calibrate decision threshold strictly on validation normal images
    best_ckpt = torch.load(best_ckpt_path, map_location=device, weights_only=False)
    model.load_state_dict(best_ckpt["model_state_dict"])
    model.eval()

    val_maps_list: List[np.ndarray] = []
    with torch.no_grad():
        for batch in val_loader:
            imgs = batch["image"].to(device)
            recon, _ = model(imgs)
            raw_maps = compute_pixel_error_map(imgs, recon).cpu().numpy()
            for rm in raw_maps:
                val_maps_list.append(smooth_anomaly_map(rm, sigma=4.0))

    val_maps = np.stack(val_maps_list, axis=0)
    val_scores = compute_autoencoder_image_scores(val_maps, top_k_fraction=config.score_top_k_fraction)
    calibration = calibrate_threshold_from_validation(val_scores, val_maps=val_maps, k_std=3.0)

    (cat_out / "training_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
    _plot_training_curves(history, cat_out / "training_loss_curve.png", category=category)

    metadata: Dict[str, Any] = {
        "model_name": "ConvolutionalAutoencoder",
        "category": category,
        "device": str(device),
        "config": config.to_dict(),
        "training_params": {
            "epochs_requested": epochs,
            "epochs_completed": len(history["train_loss"]),
            "batch_size": batch_size,
            "learning_rate": learning_rate,
            "optimizer": "AdamW",
            "use_augmentation": use_augmentation,
            "val_ratio": val_ratio,
            "seed": seed,
            "train_samples": len(train_records),
            "val_samples": len(val_records),
            "training_seconds": round(elapsed_sec, 2),
        },
        "best_val_loss": float(best_val_loss),
        "threshold": calibration["threshold"],
        "calibration": calibration,
        "leakage_check": leakage_report,
        "checkpoint_path": str(best_ckpt_path),
    }
    (cat_out / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    logger.info(
        "Autoencoder training finished for '%s'. Best val_loss=%.6f | Calibrated threshold=%.6f",
        category,
        best_val_loss,
        calibration["threshold"],
    )
    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description="Train Convolutional Autoencoder on MVTec AD normal images.")
    parser.add_argument("--category", default="bottle")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--image-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--patience", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-aug", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    train_autoencoder(
        category=args.category,
        epochs=args.epochs,
        batch_size=args.batch_size,
        image_size=args.image_size,
        learning_rate=args.lr,
        patience=args.patience,
        seed=args.seed,
        use_augmentation=not args.no_aug,
        resume=args.resume,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
