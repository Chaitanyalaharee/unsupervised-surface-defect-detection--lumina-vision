"""OVERVIEW / Dashboard — Fast Cached Overview with Zero Eager ML Imports (v2.1)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from app.components.ui_helpers import (
    navigate_to,
    render_breadcrumbs,
    render_empty_state,
    render_kpi_card,
)
from app.services.cache_service import (
    get_comparison_table,
    get_dashboard_snapshot,
    get_downloaded_categories,
    get_model_availability_map,
)
from src.utils.config import ALL_CATEGORIES


def render_dashboard_page(
    _db,
    _predictor,
    selected_category: str,
    selected_model: str,
) -> None:
    render_breadcrumbs("OVERVIEW", "Dashboard")

    st.markdown(
        """
        <div class="hero-card">
            <span class="hero-pill">LUMINA VISION OS · DEEP OPTICAL QUALITY INTELLIGENCE</span>
            <h1 class="hero-headline">Autonomous Surface Anomaly Detection & Defect Localization</h1>
            <p class="hero-sub">
                Enterprise unsupervised computer vision engine powered by PatchCore memory banks and Convolutional Autoencoders across all 15 MVTec AD industrial manufacturing domains.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    b1, b2, b3, _ = st.columns([1.1, 1.1, 1.1, 1.6])
    with b1:
        st.button("⚡ Start AI Inspection", type="primary", width="stretch", on_click=navigate_to, args=("Inspection Studio",))
    with b2:
        st.button("🧠 Explore AI Models", width="stretch", on_click=navigate_to, args=("AI Model Explorer",))
    with b3:
        st.button("🎬 Launch Live Demo", width="stretch", on_click=navigate_to, args=("Live Demo Centre",))

    stats, recent = get_dashboard_snapshot()
    downloaded_cats = get_downloaded_categories()
    model_avail = get_model_availability_map()
    trained_cats = [c for c, ms in model_avail.items() if ms]
    total_trained_models = sum(len(ms) for ms in model_avail.values())

    st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Total Inspections", str(stats["total_inspections"]), "SQLite records")
    with k2:
        render_kpi_card("Normal Inspections", str(stats["normal_products"]), "Below threshold")
    with k3:
        render_kpi_card("Potential Defects", str(stats["defective_products"]), f"{stats['defect_detection_rate_pct']:.1f}% rate")
    with k4:
        render_kpi_card(
            "Category Coverage",
            f"{len(trained_cats)} / {len(ALL_CATEGORIES)}",
            f"Downloaded: {len(downloaded_cats)} | Supported: {len(ALL_CATEGORIES)}",
        )
    with k5:
        render_kpi_card("Trained Models", str(total_trained_models), f"Active: {selected_model} ({selected_category})")

    st.markdown("---")

    # Interactive Category Quick-Launcher Catalog
    st.markdown("### 🏭 Industrial Product Catalog (15 Categories)")
    st.caption("Click **Inspect** on any product to jump directly into Inspection Studio with pre-loaded defect samples.")

    CATEGORY_ICONS = {
        "bottle": "🍾", "cable": "🔌", "capsule": "💊", "hazelnut": "🌰",
        "metal_nut": "🔩", "pill": "💊", "screw": "🪛", "toothbrush": "🪥",
        "transistor": "⚡", "zipper": "🤐", "carpet": "🧶", "grid": "▦",
        "leather": "🛋️", "tile": "🧱", "wood": "🪵",
    }

    def _select_cat_and_inspect(cat: str):
        st.session_state["studio_category"] = cat
        st.session_state["nav_page"] = "Inspection Studio"

    cat_cols = st.columns(5)
    for idx, cat in enumerate(ALL_CATEGORIES):
        col = cat_cols[idx % 5]
        with col:
            ms = model_avail.get(cat, [])
            icon = CATEGORY_ICONS.get(cat, "📦")
            title = cat.replace("_", " ").title()
            has_pc = "PatchCore" in ms
            has_ae = "Autoencoder" in ms
            
            badges = []
            if has_pc:
                badges.append('<span class="cat-badge ready">PC 🟢</span>')
            if has_ae:
                badges.append('<span class="cat-badge ready">AE 🟢</span>')
            else:
                badges.append('<span class="cat-badge">AE ⏳</span>')
                
            badge_html = "".join(badges)
            
            st.markdown(
                f"""
                <div class="cat-card">
                    <div class="cat-icon">{icon}</div>
                    <div class="cat-title">{title}</div>
                    <div class="cat-badge-wrap">{badge_html}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.button(f"Inspect {title}", key=f"quick_cat_{cat}", width="stretch", on_click=_select_cat_and_inspect, args=(cat,))
    c_left, c_right = st.columns([1.0, 1.25], gap="medium")

    with c_left:
        st.subheader("Inspection Outcome Distribution")
        if stats["total_inspections"] == 0:
            render_empty_state("No Inspections Yet", "Run an inspection to populate live SQLite charts.")
        else:
            chart_df = pd.DataFrame(
                {
                    "Outcome": ["NORMAL", "POTENTIAL DEFECT"],
                    "Count": [stats["normal_products"], stats["defective_products"]],
                }
            )
            fig = px.pie(
                chart_df,
                names="Outcome",
                values="Count",
                hole=0.62,
                color="Outcome",
                color_discrete_map={"NORMAL": "#10b981", "POTENTIAL DEFECT": "#f43f5e"},
                template="plotly_dark",
            )
            fig.update_layout(
                paper_bgcolor="rgba(16, 22, 34, 0.75)",
                plot_bgcolor="rgba(16, 22, 34, 0.75)",
                font_color="#cbd5e1",
                legend=dict(orientation="h", yanchor="bottom", y=-0.12, xanchor="center", x=0.5),
                margin=dict(t=12, b=36, l=12, r=12),
                height=265,
            )
            st.plotly_chart(fig, width="stretch")

    with c_right:
        st.subheader("Dataset & Trained Model Availability")
        rows = []
        for cat in ALL_CATEGORIES:
            ms = model_avail.get(cat, [])
            if cat in downloaded_cats or ms:
                rows.append(
                    {
                        "Category": cat,
                        "Dataset": "Downloaded" if cat in downloaded_cats else "Missing",
                        "Autoencoder": "Trained" if "Autoencoder" in ms else "Not Trained",
                        "PatchCore": "Trained" if "PatchCore" in ms else "Not Trained",
                    }
                )
        if rows:
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        st.caption(
            f"Supported: {len(ALL_CATEGORIES)} MVTec AD categories · Downloaded locally: {len(downloaded_cats)} · "
            f"Trained categories: {len(trained_cats)} · Available trained models: {total_trained_models}."
        )

    p_col, r_col = st.columns([1.0, 1.25], gap="medium")
    with p_col:
        st.subheader("Model Benchmark Summary")
        eval_frames = [df for cat in ALL_CATEGORIES if (df := get_comparison_table(cat)) is not None]
        if eval_frames:
            summary_df = pd.concat(eval_frames, ignore_index=True)[
                ["Model", "Category", "Image ROC-AUC", "F1-Score", "Pixel AUROC"]
            ]
            st.dataframe(summary_df, width="stretch", hide_index=True)
        else:
            render_empty_state("No Evaluation Files", "Run `python -m src.evaluation.comparison --category bottle`.")

    with r_col:
        st.subheader("Recent Inspection Activity")
        if recent:
            recent_df = pd.DataFrame(recent)[
                ["inspection_id", "filename", "category", "model_used", "predicted_status", "anomaly_score"]
            ]
            st.dataframe(recent_df, width="stretch", hide_index=True)
        else:
            render_empty_state("No Recent Activity", "Saved inspections will appear here.")

    st.markdown("---")
    q1, q2, q3, q4 = st.columns(4)
    for col, label, page_target in (
        (q1, "🔬 Inspection Studio", "Inspection Studio"),
        (q2, "🎬 Live Demo Centre", "Live Demo Centre"),
        (q3, "📈 Performance Analytics", "Performance Analytics"),
        (q4, "📜 Inspection History", "Inspection History"),
    ):
        with col:
            st.button(label, key=f"dash_q_{page_target}", width="stretch", on_click=navigate_to, args=(page_target,))
