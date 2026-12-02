"""INSPECTION / Anomaly Visualization — Dark Spatial Localization Explorer (v2.1)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from app.components.ui_helpers import (
    navigate_to,
    render_empty_state,
    render_page_banner,
    render_status_badge,
)


def render_visualization_page() -> None:
    render_page_banner(
        "Anomaly Visualization",
        "Inspect spatial defect localization, normalized pixel-intensity heatmaps, and detected hotspot bounding boxes.",
        group="INSPECTION",
    )

    result = st.session_state.get("last_prediction")
    if result is None:
        render_empty_state(
            "No Active Inspection Result",
            "Run an inspection in Inspection Studio or Live Demo Centre to explore spatial anomaly maps here.",
        )
        st.button("Open Inspection Studio", type="primary", on_click=navigate_to, args=("Inspection Studio",))
        return

    h1, h2, h3, h4 = st.columns([1.3, 1.0, 1.0, 1.0])
    with h1:
        render_status_badge(result.status)
    with h2:
        st.metric("Category · Model", f"{result.category} · {result.model_name}")
    with h3:
        st.metric("Anomaly Score", f"{result.anomaly_score:.5f}")
    with h4:
        st.metric("Peak Intensity", f"{float(result.normalized_map.max()):.3f}")

    c1, c2, c3, c4 = st.columns(4)
    c1.image(result.original_rgb, caption="Original Input", width="stretch")
    c2.image(result.heatmap_rgb, caption="Anomaly Heatmap", width="stretch")
    c3.image(result.overlay_rgb, caption="Heatmap Overlay", width="stretch")
    c4.image(result.annotated_regions_rgb, caption="Suspicious Regions", width="stretch")

    fig = px.imshow(
        result.normalized_map,
        color_continuous_scale="Turbo",
        zmin=0.0,
        zmax=1.0,
        labels={"color": "Intensity"},
        template="plotly_dark",
        title="Interactive Pixel-Level Anomaly Intensity Map",
    )
    fig.update_layout(
        paper_bgcolor="rgba(16, 22, 34, 0.75)",
        plot_bgcolor="rgba(13, 17, 26, 0.8)",
        font_color="#cbd5e1",
        height=420,
        margin=dict(t=42, b=16, l=16, r=16),
    )
    st.plotly_chart(fig, width="stretch")

    if result.suspicious_regions:
        st.subheader("Detected Suspicious Regions")
        st.dataframe(pd.DataFrame(result.suspicious_regions), width="stretch", hide_index=True)
    else:
        st.success("No localized regions exceeded the 0.60 hotspot threshold.")
