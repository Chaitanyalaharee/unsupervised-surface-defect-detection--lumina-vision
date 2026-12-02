import numpy as np
from pathlib import Path
from src.inference.predictor import AnomalyPredictor
from src.utils.config import DATASET_ROOT
from PIL import Image

predictor = AnomalyPredictor()

print("=== CHECKING ALL CAPSULE SAMPLES ===")
capsule_dir = DATASET_ROOT / "capsule" / "test"
for defect_type in capsule_dir.iterdir():
    if not defect_type.is_dir():
        continue
    sample = next(defect_type.glob("*.png"), None)
    if sample:
        res = predictor.predict_image(sample, category="capsule", model_name="PatchCore", input_source="Upload Image", filename=sample.name)
        print(f"Defect: {defect_type.name:<15} | Score: {res.anomaly_score:.4f} | Thresh: {res.threshold:.4f} | Status: {res.status:<20} | Type: {res.evaluation_type} | Mismatch: {not res.is_category_compatible}")

print("\n=== CHECKING ALL PILL SAMPLES ===")
pill_dir = DATASET_ROOT / "pill" / "test"
for defect_type in pill_dir.iterdir():
    if not defect_type.is_dir():
        continue
    sample = next(defect_type.glob("*.png"), None)
    if sample:
        res = predictor.predict_image(sample, category="pill", model_name="PatchCore", input_source="Upload Image", filename=sample.name)
        print(f"Defect: {defect_type.name:<15} | Score: {res.anomaly_score:.4f} | Thresh: {res.threshold:.4f} | Status: {res.status:<20} | Type: {res.evaluation_type} | Mismatch: {not res.is_category_compatible}")
