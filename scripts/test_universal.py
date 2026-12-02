import numpy as np
from pathlib import Path
from src.inference.predictor import AnomalyPredictor
from src.utils.config import DATASET_ROOT
from PIL import Image

predictor = AnomalyPredictor()

print("\n=== WHAT HAPPENS WHEN CAPSULE IS EVALUATED ON BOTTLE (MISMATCH) ===")
capsule_sample = next((DATASET_ROOT / "capsule" / "test" / "crack").glob("*.png"))
res = predictor.predict_image(capsule_sample, category="bottle", model_name="PatchCore", input_source="Upload Image", filename="capsule_crack.png")
print("Evaluated on Bottle:", res.status, res.evaluation_type, res.anomaly_score, res.threshold)

print("\n=== WHAT HAPPENS ON UNIVERSAL-AI FOR CAPSULE & PILL ===")
for cat in ["capsule", "pill"]:
    defect_sample = next((DATASET_ROOT / cat / "test" / "crack").glob("*.png"))
    res = predictor.predict_image(defect_sample, category="custom_universal", model_name="Universal-AI", input_source="Upload Image", filename=defect_sample.name)
    print(f"Universal-AI {cat} crack: score={res.anomaly_score:.4f}, thresh={res.threshold:.4f}, status={res.status}")
    
    good_sample = next((DATASET_ROOT / cat / "test" / "good").glob("*.png"))
    res_good = predictor.predict_image(good_sample, category="custom_universal", model_name="Universal-AI", input_source="Upload Image", filename=good_sample.name)
    print(f"Universal-AI {cat} good:  score={res_good.anomaly_score:.4f}, thresh={res_good.threshold:.4f}, status={res_good.status}")
