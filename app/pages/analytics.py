"""AI INTELLIGENCE / Performance Analytics — Cached Dark Diagnostics (v2.1)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.components.ui_helpers import render_empty_state, render_page_banner
from app.services.cache_service import (
    get_all_evaluated_rows,
    get_autoencoder_history,
    get_evaluation_summary,
)
from src.utils.config import ALL_CATEGORIES


def _style_dark_fig(fig: go.Figure, title: str, x_title: str, y_title: str, height: int = 340) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        title=dict(text=title, font=dict(size=14, color="#ffffff")),
        xaxis_title=x_title,
        yaxis_title=y_title,
        paper_bgcolor="rgba(16, 22, 34, 0.75)",
        plot_bgcolor="rgba(13, 17, 26, 0.8)",
        font=dict(color="#cbd5e1", size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        margin=dict(t=52, b=42, l=48, r=18),
        height=height,
    )
    fig.update_xaxes(gridcolor="rgba(255, 255, 255, 0.08)", zerolinecolor="rgba(99, 102, 241, 0.3)")
    fig.update_yaxes(gridcolor="rgba(255, 255, 255, 0.08)", zerolinecolor="rgba(99, 102, 241, 0.3)")
    return fig


def render_analytics_page(default_category: str) -> None:
    render_page_banner(
        "Performance Analytics",
        "Genuine image-level classification and pixel-level localization diagnostics from held-out MVTec AD test evaluations.",
        group="AI INTELLIGENCE",
    )

    f1, f2 = st.columns(2)
    with f1:
        category = st.selectbox(
            "Category",
            options=list(ALL_CATEGORIES),
            index=list(ALL_CATEGORIES).index(default_category) if default_category in ALL_CATEGORIES else 0,
            key="ana_cat",
        )
    with f2:
        model_filter = st.selectbox(
            "Model Filter",
            options=["Both Models", "Autoencoder", "PatchCore"],
            key="ana_model",
        )

    active_models = ("Autoencoder", "PatchCore") if model_filter == "Both Models" else (model_filter,)
    summary = get_evaluation_summary(category)

    if summary is not None:
        models = summary.get("models", {})

        st.markdown("### Image-Level Detection vs. Pixel-Level Localization")
        kpi_cols = st.columns(len(active_models))
        for idx, m_name in enumerate(active_models):
            with kpi_cols[idx]:
                m = models.get(m_name)
                if not m:
                    st.info(f"{m_name} evaluation unavailable for '{category}'.")
                    continue
                im = m["image_metrics"]
                st.markdown(f"**{m_name}** (n={im['total_samples']} test images)")
                c_a, c_b, c_c, c_d = st.columns(4)
                c_a.metric("Image ROC-AUC", f"{im['roc_auc']:.4f}" if im["roc_auc"] is not None else "N/A")
                c_b.metric("PR-AUC", f"{im['pr_auc']:.4f}" if im["pr_auc"] is not None else "N/A")
                c_c.metric("F1-Score", f"{im['f1_score']:.4f}")
                c_d.metric("Pixel AUROC", f"{m['pixel_auroc']:.4f}" if m.get("pixel_auroc") is not None else "N/A")

                p_a, p_b, p_c = st.columns(3)
                p_a.metric("Precision", f"{im['precision']:.4f}")
                p_b.metric("Recall", f"{im['recall']:.4f}")
                p_c.metric("Latency", f"{m['mean_inference_ms']:.1f} ms")

        c1, c2 = st.columns(2, gap="medium")
        with c1:
            roc_fig = go.Figure()
            for name, color in (("Autoencoder", "#38bdf8"), ("PatchCore", "#22c55e")):
                if name not in active_models:
                    continue
                m = models.get(name)
                if m and m["image_metrics"]["roc_curve"]["fpr"]:
                    rc = m["image_metrics"]["roc_curve"]
                    auc_v = m["image_metrics"]["roc_auc"]
                    roc_fig.add_trace(
                        go.Scatter(
                            x=rc["fpr"],
                            y=rc["tpr"],
                            mode="lines",
                            name=f"{name} ({auc_v:.4f})" if auc_v is not None else name,
                            line=dict(width=2.5, color=color),
                        )
                    )
            roc_fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Random", line=dict(dash="dash", color="#64748b")))
            _style_dark_fig(roc_fig, "Image-Level ROC Curve", "False Positive Rate", "True Positive Rate")
            st.plotly_chart(roc_fig, width="stretch")

        with c2:
            pr_fig = go.Figure()
            for name, color in (("Autoencoder", "#38bdf8"), ("PatchCore", "#22c55e")):
                if name not in active_models:
                    continue
                m = models.get(name)
                if m and m["image_metrics"]["pr_curve"]["recall"]:
                    pc = m["image_metrics"]["pr_curve"]
                    pr_auc = m["image_metrics"]["pr_auc"]
                    pr_fig.add_trace(
                        go.Scatter(
                            x=pc["recall"],
                            y=pc["precision"],
                            mode="lines",
                            name=f"{name} ({pr_auc:.4f})" if pr_auc is not None else name,
                            line=dict(width=2.5, color=color),
                        )
                    )
            _style_dark_fig(pr_fig, "Precision-Recall Curve", "Recall", "Precision")
            st.plotly_chart(pr_fig, width="stretch")

        st.subheader("Confusion Matrices & Per-Defect Subclass Recall")
        cm_cols = st.columns(len(active_models), gap="medium")
        for idx, name in enumerate(active_models):
            with cm_cols[idx]:
                m = models.get(name)
                if not m:
                    continue
                cm = m["image_metrics"]["confusion_matrix"]
                z = [[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]]
                fig_cm = px.imshow(
                    z,
                    x=["Pred: Normal", "Pred: Defect"],
                    y=["Actual: Normal", "Actual: Defect"],
                    text_auto=True,
                    color_continuous_scale="Blues",
                    template="plotly_dark",
                    title=f"{name} Confusion Matrix",
                )
                fig_cm.update_layout(
                    paper_bgcolor="rgba(16, 22, 34, 0.75)",
                    plot_bgcolor="rgba(13, 17, 26, 0.8)",
                    font_color="#cbd5e1",
                    margin=dict(t=42, b=24, l=24, r=24),
                    height=280,
                )
                st.plotly_chart(fig_cm, width="stretch")

                if m.get("defect_breakdown"):
                    with st.expander(f"{name} Per-Defect Subclass Breakdown", expanded=True):
                        st.dataframe(pd.DataFrame(m["defect_breakdown"]), width="stretch", hide_index=True)
    else:
        render_empty_state(
            f"Evaluation Not Run for '{category}'",
            f"Run `python -m src.evaluation.comparison --category {category}` after training to generate metrics.",
        )

    st.markdown("---")
    hist = get_autoencoder_history(category)
    if hist is not None:
        epochs = list(range(1, len(hist.get("train_loss", [])) + 1))
        loss_fig = go.Figure()
        loss_fig.add_trace(go.Scatter(x=epochs, y=hist.get("train_loss", []), mode="lines+markers", name="Train Loss", line=dict(color="#38bdf8")))
        loss_fig.add_trace(go.Scatter(x=epochs, y=hist.get("val_loss", []), mode="lines+markers", name="Validation Loss", line=dict(color="#f59e0b")))
        _style_dark_fig(loss_fig, f"Autoencoder Training & Validation Loss — {category}", "Epoch", "Reconstruction Loss", height=310)
        st.plotly_chart(loss_fig, width="stretch")

    all_rows = get_all_evaluated_rows()
    if all_rows:
        st.subheader("Evaluated Category Summary")
        st.dataframe(pd.DataFrame(all_rows), width="stretch", hide_index=True)
