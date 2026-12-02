import numpy as np
from src.models.universal_detector import UniversalAnomalyDetector
from src.utils.config import DATASET_ROOT

u_det = UniversalAnomalyDetector()

for cat in ["capsule", "pill"]:
    good_sample = next((DATASET_ROOT / cat / "test" / "good").glob("*.png"))
    res_good = u_det.predict(good_sample)
    
    crack_sample = next((DATASET_ROOT / cat / "test" / "crack").glob("*.png"))
    res_crack = u_det.predict(crack_sample)
    
    print(f"{cat} GOOD : score={res_good['anomaly_score']:.4f}, thresh={res_good['threshold']:.4f}, regions={len(res_good['suspicious_regions'])}")
    print(f"{cat} CRACK: score={res_crack['anomaly_score']:.4f}, thresh={res_crack['threshold']:.4f}, regions={len(res_crack['suspicious_regions'])}")
