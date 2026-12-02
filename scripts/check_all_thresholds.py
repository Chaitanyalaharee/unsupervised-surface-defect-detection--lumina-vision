import json
from pathlib import Path
from src.inference.predictor import AnomalyPredictor
from src.utils.config import DATASET_ROOT, ALL_CATEGORIES

predictor = AnomalyPredictor()

print(f"{'Category':<12} | {'Thresh':<8} | {'Good Max':<8} | {'Defect Min':<10} | {'Defect Mean':<11} | {'Status':<10}")
print("-" * 75)

for cat in ALL_CATEGORIES:
    test_dir = DATASET_ROOT / cat / "test"
    if not test_dir.exists():
        continue
    good_samples = list((test_dir / "good").glob("*.png"))[:10]
    good_scores = [predictor.predict_image(p, category=cat, model_name="PatchCore").anomaly_score for p in good_samples]
    good_max = max(good_scores) if good_scores else 0
    
    defect_scores = []
    for d in test_dir.iterdir():
        if d.is_dir() and d.name != "good":
            samples = list(d.glob("*.png"))[:3]
            for p in samples:
                defect_scores.append(predictor.predict_image(p, category=cat, model_name="PatchCore").anomaly_score)
    
    meta_path = Path("artifacts/patchcore") / cat / "metadata.json"
    with open(meta_path) as f:
        meta = json.load(f)
    thresh = meta["threshold"]
    
    defect_min = min(defect_scores) if defect_scores else 0
    defect_mean = sum(defect_scores) / len(defect_scores) if defect_scores else 0
    status = "OVERTUNED" if thresh > defect_min else "OPTIMAL"
    print(f"{cat:<12} | {thresh:<8.4f} | {good_max:<8.4f} | {defect_min:<10.4f} | {defect_mean:<11.4f} | {status:<10}")
