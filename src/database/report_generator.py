"""PDF inspection report generator using actual model inference results."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

import numpy as np
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from PIL import Image

from src.inference.predictor import PredictionResult


def _save_temp_png(rgb_array: np.ndarray, directory: Path, name: str) -> Path:
    path = directory / f"{name}.png"
    Image.fromarray(rgb_array.astype(np.uint8)).save(path)
    return path


def generate_inspection_pdf(
    result: PredictionResult,
    inspection_id: str,
    inspection_date: str,
    filename: str,
    output_path: Optional[Path | str] = None,
) -> bytes:
    """Build a downloadable PDF inspection report from genuine model output."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    # Header Banner
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 28, style="F")
    pdf.set_text_color(56, 189, 248)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(12, 7)
    pdf.cell(0, 7, "LUMINA VISION OS", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(203, 213, 225)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_x(12)
    pdf.cell(0, 6, "Automated Surface Defect Inspection Report", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_y(34)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Inspection Summary", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # Metadata table
    rows = [
        ("Inspection ID", inspection_id),
        ("Inspection Date", inspection_date),
        ("Uploaded File", Path(filename).name),
        ("Product Category", result.category),
        ("Model Architecture", result.model_name),
        ("Predicted Status", result.status),
        ("Anomaly Score", f"{result.anomaly_score:.6f}"),
        ("Decision Threshold", f"{result.threshold:.6f}"),
        ("Processing Time", f"{result.processing_time_ms:.2f} ms"),
        ("Suspicious Regions", str(len(result.suspicious_regions))),
    ]

    pdf.set_font("Helvetica", "", 10)
    for label, val in rows:
        pdf.set_fill_color(241, 245, 249)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(52, 7, label, border=1, fill=True)
        pdf.set_font("Helvetica", "", 10)
        if label == "Predicted Status":
            if result.is_defective:
                pdf.set_text_color(185, 28, 28)
            else:
                pdf.set_text_color(21, 128, 61)
            pdf.set_font("Helvetica", "B", 10)
        pdf.cell(134, 7, str(val), border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_text_color(15, 23, 42)

    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Visual Anomaly Localization", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        orig_p = _save_temp_png(result.original_rgb, tmp, "orig")
        heat_p = _save_temp_png(result.heatmap_rgb, tmp, "heat")
        overlay_p = _save_temp_png(result.overlay_rgb, tmp, "overlay")
        reg_p = _save_temp_png(result.annotated_regions_rgb, tmp, "regions")

        panels = [
            ("Original Image", orig_p),
            ("Anomaly Heatmap", heat_p),
            ("Heatmap Overlay", overlay_p),
            ("Suspicious Regions", reg_p),
        ]
        if result.reconstructed_rgb is not None:
            recon_p = _save_temp_png(result.reconstructed_rgb, tmp, "recon")
            panels.insert(1, ("AE Reconstruction", recon_p))

        y_img = pdf.get_y() + 2
        col_w = 186 / len(panels)
        img_w = min(col_w - 3, 42)
        for idx, (title, img_path) in enumerate(panels):
            x_pos = 12 + idx * col_w
            pdf.set_xy(x_pos, y_img)
            pdf.set_font("Helvetica", "B", 8)
            pdf.cell(col_w, 5, title, align="C")
            pdf.image(str(img_path), x=x_pos + (col_w - img_w) / 2, y=y_img + 6, w=img_w, h=img_w)

        pdf.set_y(y_img + img_w + 12)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Technical Explanation", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(186, 6, result.explanation)

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.multi_cell(
        186,
        5,
        "Note: Predictions are generated from unsupervised anomaly detection models trained on normal MVTec AD images. "
        "Decision thresholds are calibrated on held-out normal validation samples and are intended for academic research.",
    )

    raw_pdf = bytes(pdf.output())
    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw_pdf)
    return raw_pdf
