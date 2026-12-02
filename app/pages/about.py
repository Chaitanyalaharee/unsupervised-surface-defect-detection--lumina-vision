"""SYSTEM / About and Documentation — Architecture, Methodology & Project Docs."""

from __future__ import annotations

import streamlit as st

from app.components.ui_helpers import render_page_banner


def render_about_page() -> None:
    render_page_banner(
        "About & Documentation",
        "LUMINA VISION OS · Deep Unsupervised Architecture, Verification Protocols & System Documentation",
        group="SYSTEM",
    )

    st.markdown(
        """
        <div class="glass-panel">
            <h4 style="color:#818cf8;margin-top:0;">System Architecture Flow</h4>
            <div style="background:rgba(13,17,26,0.7);padding:0.85rem;border-radius:8px;font-size:0.84rem;color:#cbd5e1;border:1px solid rgba(255,255,255,0.06);">
                <code>MVTec AD / Uploaded Image</code> → <code>Multi-Stage Image Validator (PIL + OpenCV fallback)</code>
                → <code>[Dual Engine: Convolutional Autoencoder | PatchCore ResNet18 Memory Bank]</code>
                → <code>Gaussian-Smoothed Anomaly Map + Validation-Calibrated Decision Threshold</code>
                → <code>Precision Optical Workstation + SQLite Audit DB + PDF/CSV Reports</code>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    t1, t2 = st.columns(2)
    with t1:
        st.markdown(
            """
            ### Problem Statement & Objectives
            Manual surface inspection in manufacturing lines is slow, cost-prohibitive, and prone to operator fatigue, while traditional supervised classifiers fail on unexpected or novel defect types. **LUMINA VISION OS** learns exclusively from normal (`train/good`)
            images to classify unseen parts and localize suspicious defects via spatial anomaly heatmaps.

            ### Dataset & Anti-Leakage Methodology
            - **Benchmark:** MVTec AD (10 object categories + 5 texture categories).
            - **Anti-Leakage Split:** `train/good` is split deterministically into `train` (85%) and `val` (15%); `test/` is strictly isolated for final evaluation.
            - **Validation-Only Thresholding:** Decision cutoffs (`max(mean + 3·std, p99)`) are calibrated on normal validation scores without touching test labels.
            """
        )
    with t2:
        st.markdown(
            """
            ### Algorithms & Technology Stack
            - **Model A — Convolutional Autoencoder:** PyTorch 5-stage encoder-decoder with bilinear upsampling and `0.7·MSE + 0.3·L1` loss.
            - **Model B — PatchCore-Style Detector:** Frozen `ResNet18` (`layer2` + `layer3`) 384-D locally pooled embeddings + greedy k-center coreset + L2 nearest-neighbor search (`FAISS` / chunked `torch.cdist`).
            - **Stack:** Python 3.11, PyTorch, torchvision, OpenCV, Pillow, NumPy, Pandas, Scikit-learn, Plotly, Streamlit, SQLite, fpdf2, Pytest.
            """
        )

    st.markdown("---")
    l1, l2 = st.columns(2)
    with l1:
        st.markdown(
            """
            ### Known Limitations
            - Autoencoders can occasionally reconstruct subtle or low-contrast defects, reducing recall.
            - Pretrained CNN descriptors assume consistent framing and lighting.
            - Locally, only the `bottle` category has trained model weights; the remaining 14 categories require local or Colab GPU training before live inference.
            - Benchmark metrics do not certify commercial or safety-critical factory deployment without site-specific qualification.
            """
        )
    with l2:
        st.markdown(
            """
            ### Project Documentation Files
            - `README.md` — Setup, training, Colab transfer, and troubleshooting guide
            - `docs/PROJECT_REPORT.md` — 31-section academic project report
            - `docs/VIVA_PREPARATION.md` — 62 technical Q&As, formulas, and defense pitches
            - `reports/INDUSTRIAL_AI_VISION_Presentation_bottle.pptx` — 18-slide presentation
            - `FINAL_AUDIT_REPORT.md` — Complete verification & test audit
            """
        )
