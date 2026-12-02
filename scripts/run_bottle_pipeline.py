"""End-to-end verified training, evaluation, and artifact generation pipeline for MVTec AD."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT_PATH = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT_PATH) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_PATH))

from scripts.create_notebooks import build_all_notebooks
from scripts.generate_academic_report import build_academic_report
from scripts.generate_ppt import build_presentation
from src.data.augmentation import save_augmentation_comparison
from src.data.dataset_loader import MVTecDatasetManager, create_category_sample_grid
from src.database.database import InspectionDatabase
from src.evaluation.comparison import run_category_evaluation
from src.training.train_autoencoder import train_autoencoder
from src.training.train_patchcore import train_patchcore
from src.utils.config import AUTOENCODER_ARTIFACTS_DIR, DATASET_ROOT, REPORTS_DIR
from src.utils.logger import get_logger

logger = get_logger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run full MVTec AD training & evaluation pipeline.")
    parser.add_argument("--category", default="bottle")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--ae-image-size", type=int, default=128)
    parser.add_argument("--pc-image-size", type=int, default=256)
    parser.add_argument("--skip-ae", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    mgr = MVTecDatasetManager(DATASET_ROOT)
    if args.category not in mgr.discover_available_categories():
        raise FileNotFoundError(
            f"Category '{args.category}' not found under {DATASET_ROOT}. "
            f"Run: python scripts/download_mvtec.py --category {args.category}"
        )

    logger.info("1. Generating dataset sample grid and augmentation comparison...")
    create_category_sample_grid(mgr, args.category, REPORTS_DIR / f"{args.category}_samples.png")
    train_recs, _ = mgr.get_train_val_split(args.category, val_ratio=0.15, seed=args.seed, verify_images=True)
    save_augmentation_comparison(
        train_recs[0].image_path,
        args.category,
        REPORTS_DIR / f"{args.category}_augmentation.png",
        num_variants=4,
        seed=args.seed,
    )

    ae_meta_path = AUTOENCODER_ARTIFACTS_DIR / args.category / "metadata.json"
    if args.skip_ae and ae_meta_path.is_file():
        logger.info("2. Reusing existing Autoencoder checkpoint from %s", ae_meta_path)
        ae_meta = json.loads(ae_meta_path.read_text(encoding="utf-8"))
    else:
        logger.info("2. Training Convolutional Autoencoder...")
        ae_meta = train_autoencoder(
            category=args.category,
            epochs=args.epochs,
            batch_size=args.batch_size,
            image_size=args.ae_image_size,
            base_channels=24,
            latent_channels=96,
            seed=args.seed,
        )

    logger.info("3. Building PatchCore Memory Bank (ResNet18)...")
    pc_meta = train_patchcore(
        category=args.category,
        backbone_name="resnet18",
        image_size=args.pc_image_size,
        batch_size=args.batch_size,
        coreset_sampling_ratio=0.15,
        seed=args.seed,
    )

    logger.info("4. Evaluating & comparing both models on held-out test split...")
    summary = run_category_evaluation(category=args.category)

    db = InspectionDatabase()
    for m_name, m_data in summary["models"].items():
        im = m_data["image_metrics"]
        is_ae = m_name == "Autoencoder"
        db.record_experiment(
            experiment_id=f"{args.category}_{m_name.lower()}_seed{args.seed}",
            model_architecture="ConvolutionalAutoencoder" if is_ae else "PatchCore(ResNet18)",
            category=args.category,
            image_size=args.ae_image_size if is_ae else args.pc_image_size,
            seed=args.seed,
            epochs=ae_meta["training_params"]["epochs_completed"] if is_ae else None,
            optimizer="AdamW" if is_ae else "FrozenBackbone+Coreset",
            learning_rate=ae_meta["training_params"]["learning_rate"] if is_ae else None,
            loss_function=ae_meta["config"]["loss_type"] if is_ae else "L2_NearestNeighbor",
            roc_auc=im["roc_auc"],
            precision=im["precision"],
            recall=im["recall"],
            f1_score=im["f1_score"],
            pixel_auroc=m_data.get("pixel_auroc"),
            checkpoint_path=ae_meta.get("checkpoint_path") if is_ae else pc_meta.get("metadata", {}).get("checkpoint_path"),
        )

    logger.info("5. Generating notebooks, academic report, and PPTX presentation...")
    build_all_notebooks()
    build_academic_report(category=args.category)
    build_presentation(category=args.category)
    logger.info("Pipeline completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
