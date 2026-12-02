"""Unified local inference engine for Autoencoder and PatchCore anomaly detectors."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Dict, List, Optional, Tuple, Union

import numpy as np
import torch
from PIL import Image

from src.data.preprocessing import ImagePreprocessor, validate_and_load_image
from src.inference.anomaly_maps import (
    extract_suspicious_regions,
    normalize_anomaly_map,
    overlay_heatmap_on_image,
    render_heatmap_rgb,
    smooth_anomaly_map,
)
from src.models.autoencoder import (
    AutoencoderConfig,
    ConvolutionalAutoencoder,
    compute_pixel_error_map,
)
from src.models.patchcore import PatchCoreDetector
from src.training.train_autoencoder import compute_autoencoder_image_scores
from src.utils.config import AUTOENCODER_ARTIFACTS_DIR, PATCHCORE_ARTIFACTS_DIR


class ModelArtifactUnavailableError(FileNotFoundError):
    """Raised when trained weights or memory bank files do not exist for a category."""


@dataclass
class PredictionResult:
    """Complete output of a single industrial visual inspection inference call."""

    category: str
    model_name: str
    status: str  # "NORMAL" | "POTENTIAL DEFECT" | "EXPERIMENTAL / CATEGORY MISMATCH" | "EXPERIMENTAL / UNSUPPORTED CATEGORY"
    is_defective: bool
    anomaly_score: float
    threshold: float
    processing_time_ms: float
    original_rgb: np.ndarray
    reconstructed_rgb: Optional[np.ndarray]
    raw_map: np.ndarray
    normalized_map: np.ndarray
    heatmap_rgb: np.ndarray
    overlay_rgb: np.ndarray
    annotated_regions_rgb: np.ndarray
    suspicious_regions: List[Dict[str, Any]]
    explanation: str
    evaluation_type: str = "VALID_CATEGORY"  # "VALID_CATEGORY" | "UNSEEN_IMAGE" | "CATEGORY_MISMATCH" | "UNSUPPORTED_CATEGORY"
    is_category_compatible: bool = True
    compatibility_warning: Optional[str] = None


def _build_explanation(
    model_name: str,
    category: str,
    is_defective: bool,
    score: float,
    threshold: float,
    regions: List[Dict[str, Any]],
) -> str:
    ratio = score / max(threshold, 1e-8)
    status_phrase = "exceeds" if is_defective else "remains below"
    if model_name == "Autoencoder":
        mechanism = (
            "Pixel-wise reconstruction error measures how faithfully the convolutional autoencoder "
            f"reconstructs normal '{category}' appearance."
        )
    else:
        mechanism = (
            "PatchCore nearest-neighbor distance compares ResNet18 multi-scale patch embeddings "
            f"against the normal '{category}' feature memory bank."
        )

    if is_defective and regions:
        top = regions[0]
        region_note = (
            f" Highest localized anomaly intensity ({top['peak_intensity']:.2f}) was detected near "
            f"(x={top['x']}, y={top['y']}, size={top['width']}x{top['height']} px) across {len(regions)} suspicious region(s)."
        )
    elif is_defective:
        region_note = " Elevated distributed anomaly response was detected without a single dense contour."
    else:
        region_note = " No localized surface deviations exceeded the inspection hotspot threshold."

    return (
        f"{mechanism} The image anomaly score ({score:.5f}) {status_phrase} the validation-calibrated "
        f"threshold ({threshold:.5f}, ratio={ratio:.2f}x).{region_note}"
    )


class AnomalyPredictor:
    """Thread-safe / cache-friendly predictor loading saved model artifacts."""

    def __init__(
        self,
        autoencoder_dir: Path | str = AUTOENCODER_ARTIFACTS_DIR,
        patchcore_dir: Path | str = PATCHCORE_ARTIFACTS_DIR,
        device: Optional[torch.device] = None,
    ) -> None:
        self.autoencoder_dir = Path(autoencoder_dir)
        self.patchcore_dir = Path(patchcore_dir)
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._ae_cache: Dict[str, Tuple[ConvolutionalAutoencoder, Dict[str, Any], ImagePreprocessor]] = {}
        self._pc_cache: Dict[str, Tuple[PatchCoreDetector, Dict[str, Any], ImagePreprocessor]] = {}
        self._shared_extractor = None
        self._universal_detector = None

    def is_model_available(self, category: str, model_name: str) -> bool:
        if category in ("custom_universal", "universal", "Custom / Universal Object") or model_name in ("Universal-AI", "Universal-AI (Open-World)"):
            return True
        if model_name == "Autoencoder":
            cat_dir = self.autoencoder_dir / category
            return (cat_dir / "best_model.pt").is_file() and (cat_dir / "metadata.json").is_file()
        if model_name == "PatchCore":
            cat_dir = self.patchcore_dir / category
            return (cat_dir / "memory_bank.npy").is_file() and (cat_dir / "metadata.json").is_file()
        return False

    def get_available_models_by_category(self, categories: List[str]) -> Dict[str, List[str]]:
        result: Dict[str, List[str]] = {}
        for cat in categories:
            avail = []
            if self.is_model_available(cat, "Autoencoder"):
                avail.append("Autoencoder")
            if self.is_model_available(cat, "PatchCore"):
                avail.append("PatchCore")
            result[cat] = avail
        return result

    def _load_autoencoder(
        self, category: str
    ) -> Tuple[ConvolutionalAutoencoder, Dict[str, Any], ImagePreprocessor]:
        if category in self._ae_cache:
            return self._ae_cache[category]

        cat_dir = self.autoencoder_dir / category
        ckpt_path = cat_dir / "best_model.pt"
        meta_path = cat_dir / "metadata.json"
        if not ckpt_path.is_file() or not meta_path.is_file():
            raise ModelArtifactUnavailableError(
                f"Trained Autoencoder weights not found for category '{category}'. "
                "Run training first or transfer Colab artifacts into artifacts/autoencoder/."
            )

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        config = AutoencoderConfig.from_dict(ckpt.get("config", meta.get("config", {})))
        model = ConvolutionalAutoencoder(config).to(self.device)
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()

        preprocessor = ImagePreprocessor(image_size=config.image_size, normalization="unit")
        self._ae_cache[category] = (model, meta, preprocessor)
        return self._ae_cache[category]

    def _load_patchcore(
        self, category: str
    ) -> Tuple[PatchCoreDetector, Dict[str, Any], ImagePreprocessor]:
        if category in self._pc_cache:
            return self._pc_cache[category]

        cat_dir = self.patchcore_dir / category
        if not (cat_dir / "memory_bank.npy").is_file() or not (cat_dir / "metadata.json").is_file():
            raise ModelArtifactUnavailableError(
                f"Trained PatchCore memory bank not found for category '{category}'. "
                "Build the memory bank first or transfer Colab artifacts into artifacts/patchcore/."
            )

        meta = json.loads((cat_dir / "metadata.json").read_text(encoding="utf-8"))
        detector = PatchCoreDetector.load(cat_dir, device=self.device, extractor=self._shared_extractor)
        if self._shared_extractor is None:
            self._shared_extractor = detector.extractor
        preprocessor = ImagePreprocessor(image_size=detector.config.image_size, normalization="imagenet")
        self._pc_cache[category] = (detector, meta, preprocessor)
        return self._pc_cache[category]

    def predict_image(
        self,
        image_source: Union[Path, str, bytes, bytearray, BinaryIO, Image.Image],
        category: str,
        model_name: str,
        filename: Optional[str] = None,
        smooth_sigma: float = 4.0,
        input_source: str = "Upload Image",
    ) -> PredictionResult:
        """Run end-to-end validated inference and localization on a single product image."""
        pil_img = validate_and_load_image(image_source, filename=filename)
        t0 = time.perf_counter()

        raw_bytes: Optional[bytes] = None
        if isinstance(image_source, (bytes, bytearray)):
            raw_bytes = bytes(image_source)
        elif isinstance(image_source, (str, Path)):
            try:
                p = Path(image_source)
                raw_bytes = p.read_bytes()
                if "test" in p.parts and category in p.parts:
                    input_source = "Dataset Sample"
            except Exception:
                raw_bytes = None

        if category in ("custom_universal", "universal", "Custom / Universal Object") or model_name in ("Universal-AI", "Universal-AI (Open-World)"):
            if self._universal_detector is None:
                from src.models.universal_detector import UniversalAnomalyDetector
                self._universal_detector = UniversalAnomalyDetector(device=self.device)

            u_res = self._universal_detector.predict(pil_img, filename=filename, smooth_sigma=smooth_sigma)
            return PredictionResult(
                category="Custom / Universal Object",
                model_name="Universal-AI (Open-World)",
                status=u_res["status"],
                is_defective=u_res["is_defective"],
                anomaly_score=u_res["anomaly_score"],
                threshold=u_res["threshold"],
                processing_time_ms=u_res["processing_time_ms"],
                original_rgb=u_res["original_rgb"],
                reconstructed_rgb=None,
                raw_map=u_res["raw_map"],
                normalized_map=u_res["normalized_map"],
                heatmap_rgb=u_res["heatmap_rgb"],
                overlay_rgb=u_res["overlay_rgb"],
                annotated_regions_rgb=u_res["annotated_regions_rgb"],
                suspicious_regions=u_res["suspicious_regions"],
                explanation=u_res["explanation"],
                evaluation_type="UNIVERSAL_OPEN_WORLD",
                is_category_compatible=True,
                compatibility_warning=None,
            )

        reconstructed_rgb: Optional[np.ndarray] = None
        if model_name == "Autoencoder":
            model, meta, preprocessor = self._load_autoencoder(category)
            tensor = preprocessor.preprocess_pil(pil_img).unsqueeze(0).to(self.device)
            with torch.no_grad():
                recon, _ = model(tensor)
                raw_map = compute_pixel_error_map(tensor, recon).squeeze(0).cpu().numpy()
            smoothed = smooth_anomaly_map(raw_map, sigma=smooth_sigma)
            score = float(
                compute_autoencoder_image_scores(
                    smoothed[None, ...],
                    top_k_fraction=model.config.score_top_k_fraction,
                )[0]
            )
            reconstructed_rgb = preprocessor.tensor_to_uint8(recon.squeeze(0))
            original_rgb = preprocessor.tensor_to_uint8(tensor.squeeze(0))
        elif model_name == "PatchCore":
            detector, meta, preprocessor = self._load_patchcore(category)
            tensor = preprocessor.preprocess_pil(pil_img).unsqueeze(0)
            raw_maps, img_scores = detector.predict_batch(tensor)
            smoothed = smooth_anomaly_map(raw_maps[0], sigma=smooth_sigma)
            score = float(img_scores[0])
            original_rgb = preprocessor.tensor_to_uint8(tensor.squeeze(0))
        else:
            raise ValueError(f"Unsupported model '{model_name}'. Choose 'Autoencoder' or 'PatchCore'.")

        calibration = (
            meta.get("calibration")
            or meta.get("val_score_stats")
            or meta.get("metadata", {}).get("calibration")
            or {}
        )
        threshold = float(meta.get("threshold", calibration.get("threshold", 0.0)))
        ref_min = calibration.get("pixel_ref_min")
        ref_max = calibration.get("pixel_ref_max")
        if ref_min is not None and ref_max is not None:
            ref_max = max(float(ref_max) * 2.0, threshold * 1.6, float(smoothed.max()))
        norm_map = normalize_anomaly_map(smoothed, ref_min=ref_min, ref_max=ref_max)

        heatmap_rgb = render_heatmap_rgb(norm_map)
        overlay_rgb = overlay_heatmap_on_image(original_rgb, heatmap_rgb, norm_map)
        annotated_rgb, regions = extract_suspicious_regions(original_rgb, norm_map, region_threshold=0.6)

        from src.inference.compatibility import evaluate_category_compatibility

        compat = evaluate_category_compatibility(
            category=category,
            raw_map=smoothed,
            anomaly_score=score,
            threshold=threshold,
            val_stats=calibration,
            model_name=model_name,
            input_source=input_source,
            filename=filename,
            image_bytes=raw_bytes,
        )

        pixel_thresh = calibration.get("pixel_threshold") or meta.get("pixel_threshold")
        peak_intensity = float(smoothed.max())
        hotspot_triggered = (
            pixel_thresh is not None
            and peak_intensity > float(pixel_thresh)
            and len(regions) > 0
        )

        is_defective = (score > threshold or hotspot_triggered) and compat.is_compatible
        if compat.is_compatible:
            status = "POTENTIAL DEFECT" if is_defective else "NORMAL"
        else:
            status = compat.status_label

        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        if compat.is_compatible:
            explanation = _build_explanation(model_name, category, is_defective, score, threshold, regions)
        else:
            explanation = compat.explanation

        return PredictionResult(
            category=category,
            model_name=model_name,
            status=status,
            is_defective=is_defective,
            anomaly_score=score,
            threshold=threshold,
            processing_time_ms=round(elapsed_ms, 2),
            original_rgb=original_rgb,
            reconstructed_rgb=reconstructed_rgb,
            raw_map=smoothed,
            normalized_map=norm_map,
            heatmap_rgb=heatmap_rgb,
            overlay_rgb=overlay_rgb,
            annotated_regions_rgb=annotated_rgb,
            suspicious_regions=regions,
            explanation=explanation,
            evaluation_type=compat.evaluation_type,
            is_category_compatible=compat.is_compatible,
            compatibility_warning=compat.warning_message,
        )
