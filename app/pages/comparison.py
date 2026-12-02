"""AI INTELLIGENCE / AI Model Explorer — Cached Architecture & Comparison (v2.1)."""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from app.components.ui_helpers import render_empty_state, render_page_banner
from app.services.cache_service import get_comparison_table, get_evaluation_summary
from src.utils.config import (
    ALL_CATEGORIES,
    AUTOENCODER_ARTIFACTS_DIR,
    PATCHCORE_ARTIFACTS_DIR,
)


def render_comparison_page(default_category: str, predictor=None) -> None:
    render_page_banner(
        "AI Model Explorer",
        "Inspect the two unsupervised deep learning architectures, real saved configurations, and empirical benchmark results.",
        group="AI INTELLIGENCE",
    )

    category = st.selectbox(
        "Category",
        options=list(ALL_CATEGORIES),
        index=list(ALL_CATEGORIES).index(default_category) if default_category in ALL_CATEGORIES else 0,
        key="ai_models_cat",
    )

    col_ae_arch, col_pc_arch = st.columns(2, gap="medium")
    with col_ae_arch:
        st.markdown(
            """
            <div class="glass-panel">
                <h4 style="color:#818cf8;margin-top:0;">Model A · Convolutional Autoencoder</h4>
                <p style="font-size:0.88rem;color:#cbd5e1;">
                    <strong>Paradigm:</strong> Unsupervised Reconstruction-Based Anomaly Detection
                </p>
                <div style="background:rgba(13,17,26,0.7);padding:0.75rem;border-radius:8px;font-size:0.8rem;color:#e2e8f0;border:1px solid rgba(255,255,255,0.06);">
                    <code>Input (3×H×W)</code> → <code>5-Stage Conv Encoder</code> → <code>Spatial Latent Bottleneck</code>
                    → <code>Bilinear Upsample + 3×3 Conv Decoder</code> → <code>Sigmoid Recon</code> → <code>0.7·MSE + 0.3·L1 Error Map</code>
                </div>
                <ul style="font-size:0.85rem;color:#94a3b8;margin-top:0.7rem;">
                    <li>Trained solely on defect-free (<code>train/good</code>) images.</li>
                    <li>Bilinear upsampling + 3×3 Conv2d avoids checkerboard artifacts.</li>
                    <li>Image score = top-1% mean of Gaussian-smoothed pixel error map.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        ae_meta_p = AUTOENCODER_ARTIFACTS_DIR / category / "metadata.json"
        if ae_meta_p.is_file():
            ae_meta = json.loads(ae_meta_p.read_text(encoding="utf-8"))
            st.success(
                f"Saved Autoencoder Ready · Size: {ae_meta['config']['image_size']}×{ae_meta['config']['image_size']} · "
                f"Epochs: {ae_meta['training_params']['epochs_completed']} · Threshold: {ae_meta['threshold']:.5f}"
            )
        else:
            st.warning(f"No trained Autoencoder checkpoint found for '{category}'.")

    with col_pc_arch:
        st.markdown(
            """
            <div class="glass-panel">
                <h4 style="color:#34d399;margin-top:0;">Model B · PatchCore-Style Memory Bank</h4>
                <p style="font-size:0.88rem;color:#cbd5e1;">
                    <strong>Paradigm:</strong> Pretrained Feature Matching &amp; Coreset Nearest-Neighbor (<em>Not a binary classifier</em>)
                </p>
                <div style="background:rgba(13,17,26,0.7);padding:0.75rem;border-radius:8px;font-size:0.8rem;color:#e2e8f0;border:1px solid rgba(255,255,255,0.06);">
                    <code>Input (3×256×256)</code> → <code>Frozen ResNet18 (layer2 + layer3)</code> → <code>3×3 Local Pool</code>
                    → <code>384-D Patch Embeddings</code> → <code>Greedy k-Center Coreset</code> → <code>Exact L2 NN Distance</code>
                </div>
                <ul style="font-size:0.85rem;color:#94a3b8;margin-top:0.7rem;">
                    <li>ResNet18 weights stay frozen as a general-purpose feature extractor.</li>
                    <li>Memory bank stores representative normal patch embeddings only.</li>
                    <li>FAISS index when installed; exact chunked <code>torch.cdist</code> fallback on Windows.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        pc_meta_p = PATCHCORE_ARTIFACTS_DIR / category / "metadata.json"
        if pc_meta_p.is_file():
            pc_meta = json.loads(pc_meta_p.read_text(encoding="utf-8"))
            st.success(
                f"Saved PatchCore Memory Bank Ready · Patches: {pc_meta['memory_bank_shape'][0]:,} × {pc_meta['memory_bank_shape'][1]} · "
                f"Threshold: {pc_meta['threshold']:.5f}"
            )
        else:
            st.warning(f"No saved PatchCore memory bank found for '{category}'.")

    st.markdown("---")
    summary = get_evaluation_summary(category)
    comp_df = get_comparison_table(category)

    if summary is None:
        render_empty_state(
            f"No Evaluation Results for '{category}'",
            f"Run `python -m src.evaluation.comparison --category {category}` after training to generate real side-by-side metrics.",
        )
        return

    if comp_df is not None:
        st.subheader(f"Empirical Comparison Table — {category}")
        st.dataframe(comp_df, width="stretch", hide_index=True)

    models = summary.get("models", {})
    ae = models.get("Autoencoder")
    pc = models.get("PatchCore")

    m_col1, m_col2 = st.columns(2)
    with m_col1:
        if ae:
            im = ae["image_metrics"]
            st.metric("Autoencoder · Image ROC-AUC", f"{im['roc_auc']:.4f}" if im["roc_auc"] is not None else "N/A")
            st.metric("Autoencoder · F1 / Pixel AUROC", f"{im['f1_score']:.4f} / {ae['pixel_auroc']:.4f}" if ae.get("pixel_auroc") else f"{im['f1_score']:.4f}")
    with m_col2:
        if pc:
            im = pc["image_metrics"]
            st.metric("PatchCore · Image ROC-AUC", f"{im['roc_auc']:.4f}" if im["roc_auc"] is not None else "N/A")
            st.metric("PatchCore · F1 / Pixel AUROC", f"{im['f1_score']:.4f} / {pc['pixel_auroc']:.4f}" if pc.get("pixel_auroc") else f"{im['f1_score']:.4f}")

    roc_img = Path(summary.get("roc_plot", ""))
    heat_img = Path(summary.get("heatmap_plot", ""))
    p1, p2 = st.columns(2)
    if roc_img.is_file():
        p1.image(str(roc_img), caption="ROC Curve Comparison", width="stretch")
    if heat_img.is_file():
        p2.image(str(heat_img), caption="Qualitative Anomaly Heatmap Comparison", width="stretch")
