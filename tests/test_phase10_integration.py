"""Phase 10 integration tests: edge cases, invalid inputs, and full pipeline verification."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from src.data.preprocessing import ImageValidationError
from src.database.database import InspectionDatabase
from src.database.report_generator import generate_inspection_pdf
from src.evaluation.comparison import run_category_evaluation
from src.inference.predictor import AnomalyPredictor, ModelArtifactUnavailableError
from src.training.train_autoencoder import train_autoencoder
from src.training.train_patchcore import train_patchcore


def _create_mini_mvtec_for_integration(root: Path, category: str = "bottle") -> Path:
    cat = root / category
    (cat / "train" / "good").mkdir(parents=True, exist_ok=True)
    (cat / "test" / "good").mkdir(parents=True, exist_ok=True)
    (cat / "test" / "contamination").mkdir(parents=True, exist_ok=True)
    (cat / "ground_truth" / "contamination").mkdir(parents=True, exist_ok=True)

    base = np.full((64, 64, 3), 100, dtype=np.uint8)
    base[16:48, 16:48] = [150, 150, 150]
    rng = np.random.default_rng(123)
    for i in range(6):
        img = np.clip(base.astype(np.int16) + rng.integers(-2, 3, size=(64, 64, 3)), 0, 255).astype(np.uint8)
        Image.fromarray(img).save(cat / "train" / "good" / f"{i:03d}.png")
    for i in range(2):
        img = np.clip(base.astype(np.int16) + rng.integers(-2, 3, size=(64, 64, 3)), 0, 255).astype(np.uint8)
        Image.fromarray(img).save(cat / "test" / "good" / f"{i:03d}.png")
    for i in range(2):
        defect = base.copy()
        defect[24:40, 24:40] = [240, 10, 10]
        Image.fromarray(defect).save(cat / "test" / "contamination" / f"{i:03d}.png")
        mask = np.zeros((64, 64), dtype=np.uint8)
        mask[24:40, 24:40] = 255
        Image.fromarray(mask).save(cat / "ground_truth" / "contamination" / f"{i:03d}_mask.png")
    return cat


def test_end_to_end_pipeline_and_edge_cases(tmp_path: Path) -> None:
    ds_root = tmp_path / "mvtec"
    ae_dir = tmp_path / "ae"
    pc_dir = tmp_path / "pc"
    res_dir = tmp_path / "results"
    db_path = tmp_path / "inspections.db"

    _create_mini_mvtec_for_integration(ds_root, "bottle")

    # 1. Train both models on normal data only
    train_autoencoder(
        category="bottle",
        dataset_root=ds_root,
        output_root=ae_dir,
        epochs=2,
        batch_size=2,
        image_size=64,
        base_channels=16,
        latent_channels=32,
        use_augmentation=False,
        seed=42,
    )
    train_patchcore(
        category="bottle",
        dataset_root=ds_root,
        output_root=pc_dir,
        image_size=64,
        batch_size=2,
        coreset_sampling_ratio=0.5,
        pretrained=False,
        seed=42,
    )

    # 2. Evaluate and compare both models on the same test split
    summary = run_category_evaluation(
        category="bottle",
        dataset_root=ds_root,
        autoencoder_dir=ae_dir,
        patchcore_dir=pc_dir,
        results_dir=res_dir,
    )
    assert "Autoencoder" in summary["models"]
    assert "PatchCore" in summary["models"]
    assert Path(summary["roc_plot"]).is_file()
    assert Path(summary["heatmap_plot"]).is_file()
    assert Path(summary["comparison_csv"]).is_file()

    # 3. Inference with normal, defective, non-square, corrupted, unsupported, and missing weights
    predictor = AnomalyPredictor(autoencoder_dir=ae_dir, patchcore_dir=pc_dir)
    db = InspectionDatabase(db_path)

    normal_img = ds_root / "bottle" / "test" / "good" / "000.png"
    defect_img = ds_root / "bottle" / "test" / "contamination" / "000.png"

    res_norm = predictor.predict_image(normal_img, "bottle", "PatchCore")
    res_def = predictor.predict_image(defect_img, "bottle", "Autoencoder")

    insp_id = db.insert_inspection(
        filename=defect_img.name,
        category="bottle",
        model_used=res_def.model_name,
        predicted_status=res_def.status,
        anomaly_score=res_def.anomaly_score,
        threshold=res_def.threshold,
        processing_time_ms=res_def.processing_time_ms,
        suspicious_regions_count=len(res_def.suspicious_regions),
        explanation=res_def.explanation,
    )
    pdf_bytes = generate_inspection_pdf(res_def, insp_id, "2026-11-11", defect_img.name)
    assert pdf_bytes.startswith(b"%PDF")
    assert res_norm.original_rgb.shape == (64, 64, 3)

    # Non-standard image dimensions (e.g., 199x87) should resize cleanly without crashing
    weird_dim_path = tmp_path / "weird_dim.jpg"
    Image.fromarray(np.full((87, 199, 3), 120, dtype=np.uint8)).save(weird_dim_path)
    res_weird = predictor.predict_image(weird_dim_path, "bottle", "PatchCore")
    assert res_weird.original_rgb.shape == (64, 64, 3)

    # Corrupted image should raise ImageValidationError
    corrupt_path = tmp_path / "broken.png"
    corrupt_path.write_bytes(b"corrupted-bytes")
    with pytest.raises(ImageValidationError):
        predictor.predict_image(corrupt_path, "bottle", "PatchCore")

    # Unsupported extension should raise ImageValidationError
    txt_path = tmp_path / "notes.txt"
    txt_path.write_text("not an image")
    with pytest.raises(ImageValidationError):
        predictor.predict_image(txt_path, "bottle", "Autoencoder")

    # Unavailable category weights should raise ModelArtifactUnavailableError
    with pytest.raises(ModelArtifactUnavailableError):
        predictor.predict_image(normal_img, "transistor", "PatchCore")
