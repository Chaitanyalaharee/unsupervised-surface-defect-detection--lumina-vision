"""DATA MANAGEMENT / Inspection History — Search, Filters, Detail View & Exports."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

import pandas as pd
import streamlit as st
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from app.components.ui_helpers import (
    render_empty_state,
    render_page_banner,
    render_status_badge,
)
from src.database.database import InspectionDatabase
from src.utils.config import ALL_CATEGORIES


@st.cache_data(ttl=120, show_spinner=False)
def _build_record_summary_pdf_cached(
    inspection_id: str,
    timestamp: str,
    filename: str,
    category: str,
    model_used: str,
    predicted_status: str,
    anomaly_score: float,
    threshold: float,
    processing_time_ms: float,
    suspicious_regions_count: int,
    explanation: str,
) -> bytes:
    """Generate a compact PDF audit summary cached by record values."""
    return _build_record_summary_pdf(
        {
            "inspection_id": inspection_id,
            "timestamp": timestamp,
            "filename": filename,
            "category": category,
            "model_used": model_used,
            "predicted_status": predicted_status,
            "anomaly_score": anomaly_score,
            "threshold": threshold,
            "processing_time_ms": processing_time_ms,
            "suspicious_regions_count": suspicious_regions_count,
            "explanation": explanation,
        }
    )


def _build_record_summary_pdf(rec: Dict[str, Any]) -> bytes:
    """Generate a compact PDF audit summary for an existing SQLite inspection record."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 26, style="F")
    pdf.set_text_color(56, 189, 248)
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_xy(12, 7)
    pdf.cell(0, 7, "LUMINA VISION OS - INSPECTION RECORD", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(203, 213, 225)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_x(12)
    pdf.cell(0, 5, f"Audit Export | {rec['inspection_id']}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_y(34)
    pdf.set_text_color(15, 23, 42)
    fields = [
        ("Inspection ID", rec["inspection_id"]),
        ("Timestamp", rec["timestamp"]),
        ("Filename", rec["filename"]),
        ("Category", rec["category"]),
        ("Model", rec["model_used"]),
        ("Status", rec["predicted_status"]),
        ("Anomaly Score", f"{rec['anomaly_score']:.6f}"),
        ("Threshold", f"{rec['threshold']:.6f}"),
        ("Latency", f"{rec['processing_time_ms']:.2f} ms"),
        ("Suspicious Regions", str(rec["suspicious_regions_count"])),
    ]
    for label, val in fields:
        pdf.set_fill_color(241, 245, 249)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(52, 7, label, border=1, fill=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(134, 7, str(val), border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "Technical Explanation", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(186, 6, str(rec.get("explanation", "")))
    return bytes(pdf.output())


def render_history_page(db: InspectionDatabase) -> None:
    render_page_banner(
        "Inspection History",
        "Searchable SQLite audit log with multi-dimensional filtering, sorting, record inspection, CSV export, and PDF download.",
        group="DATA",
    )

    f1, f2, f3, f4, f5 = st.columns([1.5, 1.0, 1.0, 1.0, 1.0])
    with f1:
        search = st.text_input("Search ID / Filename / Category", placeholder="e.g. INSP or 000.png")
    with f2:
        category = st.selectbox("Category", options=["All"] + list(ALL_CATEGORIES))
    with f3:
        model_used = st.selectbox("Model", options=["All", "PatchCore", "Autoencoder"])
    with f4:
        status = st.selectbox("Prediction", options=["All", "NORMAL", "POTENTIAL DEFECT"])
    with f5:
        sort_by = st.selectbox(
            "Sort By",
            options=["timestamp", "anomaly_score", "processing_time_ms", "category"],
        )

    d_col1, d_col2 = st.columns([1.2, 2.0])
    with d_col1:
        date_filter = st.text_input("Date Filter (YYYY-MM-DD, optional)", placeholder="e.g. 2026-11-11")
    with d_col2:
        st.markdown("<div style='height:1.7rem'></div>", unsafe_allow_html=True)
        descending = st.checkbox("Newest / Highest First", value=True)

    rows = db.get_inspections(
        search=search or None,
        category=category,
        model_used=model_used,
        status=status,
        sort_by=sort_by,
        descending=descending,
        limit=500,
    )
    if date_filter.strip():
        df_str = date_filter.strip()
        rows = [r for r in rows if df_str in str(r.get("timestamp", ""))]

    if not rows:
        render_empty_state(
            "No Matching Inspection Records",
            "Adjust your filters above or run a new inspection in Live Inspection Studio.",
        )
        return

    df = pd.DataFrame(rows)
    display_cols = [
        "inspection_id",
        "timestamp",
        "filename",
        "category",
        "model_used",
        "predicted_status",
        "anomaly_score",
        "threshold",
        "processing_time_ms",
        "suspicious_regions_count",
    ]
    st.dataframe(df[display_cols], width="stretch", hide_index=True)

    c_dl, c_detail = st.columns([1.0, 2.1])
    with c_dl:
        csv_data = db.export_inspections_csv()
        st.download_button(
            "Export Full History (CSV)",
            data=csv_data,
            file_name=f"industrial_ai_vision_history_{datetime.utcnow().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            width="stretch",
        )

    with c_detail:
        selected_id = st.selectbox("Inspect Stored Record", options=[r["inspection_id"] for r in rows])
        rec = db.get_inspection_by_id(selected_id)
        if rec:
            st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
            render_status_badge(rec["predicted_status"])
            st.write(
                f"**ID:** `{rec['inspection_id']}` · **Time:** {rec['timestamp']} · "
                f"**File:** `{rec['filename']}`"
            )
            st.write(
                f"**Category:** `{rec['category']}` · **Model:** `{rec['model_used']}` · "
                f"**Score:** `{rec['anomaly_score']:.5f}` (Threshold: `{rec['threshold']:.5f}`) · "
                f"**Latency:** `{rec['processing_time_ms']:.1f} ms`"
            )
            st.caption(rec["explanation"])
            pdf_bytes = _build_record_summary_pdf_cached(
                rec["inspection_id"],
                rec["timestamp"],
                rec["filename"],
                rec["category"],
                rec["model_used"],
                rec["predicted_status"],
                float(rec["anomaly_score"]),
                float(rec["threshold"]),
                float(rec["processing_time_ms"]),
                int(rec["suspicious_regions_count"]),
                str(rec.get("explanation", "")),
            )
            st.download_button(
                "Download Record PDF",
                data=pdf_bytes,
                file_name=f"{rec['inspection_id']}_summary.pdf",
                mime="application/pdf",
            )
            st.markdown("</div>", unsafe_allow_html=True)
