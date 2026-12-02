from src.inference.predictor import AnomalyPredictor
from src.models.universal_detector import UniversalAnomalyDetector
from src.inference.compatibility import identify_image_category
from PIL import Image

img = Image.open("test_user_bottle.png")
print("=== AUTO-CATEGORY DETECTION ===")
det_cat, conf, sims = identify_image_category(img)
print(f"Detected Category: {det_cat} (conf: {conf:.4f})")
for c in ["bottle", "capsule", "pill", "screw", "tile"]:
    print(f"Sim to {c}: {sims.get(c, 0):.4f}")

print("\n=== UNIVERSAL DETECTOR PREDICTION ===")
u_det = UniversalAnomalyDetector()
u_res = u_det.predict(img)
print(f"Universal score: {u_res['anomaly_score']:.4f}, thresh: {u_res['threshold']:.4f}, status: {u_res['status']}")
print(f"Suspicious regions: {len(u_res['suspicious_regions'])}")

print("\n=== PREDICTOR WITH BOTTLE ===")
predictor = AnomalyPredictor()
b_res = predictor.predict_image(img, category="bottle", model_name="PatchCore")
print(f"Bottle PC score: {b_res.anomaly_score:.4f}, thresh: {b_res.threshold:.4f}, status: {b_res.status}, eval: {b_res.evaluation_type}, compat: {b_res.is_category_compatible}")
print(f"Bottle PC warning: {b_res.compatibility_warning}")
