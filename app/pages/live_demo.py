"""INSPECTION / Live Demo Centre — Fast, Cached 3-Screen Guided Demos (v2.1)."""

from __future__ import annotations

import json
from typing import List, Optional, Tuple

import streamlit as st

from app.components.ui_helpers import (
    render_empty_state,
    render_page_banner,
    render_status_badge,
    render_step_progress,
)
from app.services.cache_service import (
    get_category_test_samples,
    get_downloaded_categories,
    get_predictor,
    is_model_artifact_ready,
    load_thumbnail_rgb,
)
from src.inference.anomaly_maps import overlay_heatmap_on_image
from src.utils.config import (
    ALL_CATEGORIES,
    AUTOENCODER_ARTIFACTS_DIR,
    PATCHCORE_ARTIFACTS_DIR,
)

DEMO_CARDS = [
    {
        "id": "A",
        "icon": "⚖️",
        "title": "A. Normal vs Defective Inspection",
        "desc": "Compare a defect-free product against a defective one using the same trained AI model.",
        "learn": "You will learn: How unsupervised anomaly scores separate normal parts from defects.",
    },
    {
        "id": "B",
        "icon": "🔁",
        "title": "B. Autoencoder Reconstruction",
        "desc": "Watch the Convolutional Autoencoder reconstruct normal appearance and highlight pixel errors.",
        "learn": "You will learn: How reconstruction error localizes anomalies—and when subtle defects slip through.",
    },
    {
        "id": "C",
        "icon": "🧠",
        "title": "C. PatchCore Feature Memory",
        "desc": "Inspect how frozen ResNet18 patch embeddings match against a normal coreset memory bank.",
        "learn": "You will learn: Why nearest-neighbor feature matching excels without iterative training.",
    },
    {
        "id": "D",
        "icon": "🌡️",
        "title": "D. Anomaly Heatmap Explorer",
        "desc": "Compare Ground-Truth masks against Autoencoder and PatchCore anomaly heatmaps side by side.",
        "learn": "You will learn: What heatmap colors mean and how model predictions compare to human masks.",
    },
]


@st.cache_data(ttl=60, show_spinner=False)
def _load_category_samples(category: str):
    recs = get_category_test_samples(category)
    return [r for r in recs if r.label == 0], [r for r in recs if r.label == 1]


def _get_ready_categories(_predictor=None, required_model: Optional[str] = None) -> List[str]:
    ds_cats = set(get_downloaded_categories())
    ready: List[str] = []
    for cat in ALL_CATEGORIES:
        if cat not in ds_cats:
            continue
        good_r, def_r = _load_category_samples(cat)
        if not good_r or not def_r:
            continue
        has_ae = is_model_artifact_ready(cat, "Autoencoder")
        has_pc = is_model_artifact_ready(cat, "PatchCore")
        if required_model == "Autoencoder" and has_ae:
            ready.append(cat)
        elif required_model == "PatchCore" and has_pc:
            ready.append(cat)
        elif required_model is None and (has_ae or has_pc):
            ready.append(cat)
    return ready


def _start_demo_cb(demo_id: str) -> None:
    st.session_state["demo_id"] = demo_id
    st.session_state["demo_screen"] = "guided"
    st.session_state["demo_step"] = 1
    st.session_state.pop("demo_results", None)


def _set_demo_screen_cb(screen: str) -> None:
    st.session_state["demo_screen"] = screen


def _set_demo_step_cb(step: int) -> None:
    st.session_state["demo_step"] = step


def _reset_demo_cb() -> None:
    for key in ("demo_screen", "demo_id", "demo_step", "demo_results"):
        st.session_state.pop(key, None)


def _explain_prediction(res) -> Tuple[str, str, str]:
    obs = (
        f"The {res.model_name} model analyzed the `{res.category}` image in {res.processing_time_ms:.1f} ms "
        f"and computed an image-level anomaly score of **{res.anomaly_score:.5f}**."
    )
    if res.is_defective:
        why = (
            f"The score exceeds the validation-calibrated threshold (**{res.threshold:.5f}**), "
            "indicating visual patterns that deviate from learned normal appearance."
        )
    else:
        why = (
            f"The score remains below the validation-calibrated threshold (**{res.threshold:.5f}**), "
            "consistent with normal defect-free training samples."
        )
    if res.suspicious_regions:
        top = res.suspicious_regions[0]
        where = (
            f"Peak anomaly intensity (**{top['peak_intensity']:.2f}**) was localized near "
            f"`(x={top['x']}, y={top['y']}, {top['width']}×{top['height']} px)` across {len(res.suspicious_regions)} hotspot(s)."
        )
    else:
        where = "No concentrated pixel region exceeded the 0.60 anomaly hotspot cutoff."
    return obs, why, where


def _render_screen_choose() -> None:
    st.subheader("Choose Your Demonstration")
    st.caption("Select one focused demonstration below. Each demo runs on real saved models and MVTec AD test images.")

    row1 = st.columns(2, gap="medium")
    row2 = st.columns(2, gap="medium")
    slots = [row1[0], row1[1], row2[0], row2[1]]

    for col, card in zip(slots, DEMO_CARDS):
        with col:
            st.markdown(
                f"""
                <div class="demo-card">
                    <div class="demo-icon">{card['icon']}</div>
                    <p class="demo-title">{card['title']}</p>
                    <p class="demo-desc">{card['desc']}</p>
                    <p class="demo-learn">{card['learn']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.button(
                f"Start Demo {card['id']}",
                key=f"start_demo_{card['id']}",
                type="primary",
                width="stretch",
                on_click=_start_demo_cb,
                args=(card["id"],),
            )


def _render_screen_guided() -> None:
    demo_id = st.session_state["demo_id"]
    card = next(c for c in DEMO_CARDS if c["id"] == demo_id)
    req_model = "Autoencoder" if demo_id == "B" else ("PatchCore" if demo_id == "C" else None)
    ready_cats = _get_ready_categories(required_model=req_model)

    top_l, top_r = st.columns([3.5, 1.0])
    with top_l:
        st.subheader(f"{card['icon']} {card['title']}")
    with top_r:
        st.button("← All Demos", width="stretch", on_click=_reset_demo_cb)

    if not ready_cats:
        render_empty_state(
            "No Trained Category Ready for This Demo",
            "Ensure at least one MVTec AD category (e.g. 'bottle') is downloaded with saved model artifacts.",
        )
        return

    if demo_id == "A":
        steps = ["Category", "AI Model", "Normal Sample", "Defective Sample", "Run Inspection"]
    elif demo_id == "B":
        steps = ["Category", "Choose Sample", "Run Autoencoder"]
    elif demo_id == "C":
        steps = ["Category", "Choose Sample", "Run PatchCore"]
    else:
        steps = ["Category", "Choose Sample", "Explore Heatmaps"]

    step = min(max(int(st.session_state.get("demo_step", 1)), 1), len(steps))
    st.session_state["demo_step"] = step
    render_step_progress(steps, step)

    cat = st.session_state.get("demo_sel_cat", ready_cats[0])
    if cat not in ready_cats:
        cat = ready_cats[0]
    good_recs, defect_recs = _load_category_samples(cat)

    st.markdown('<div class="glass-panel">', unsafe_allow_html=True)

    if demo_id == "A":
        if step == 1:
            st.markdown("#### Step 1 — Select Category")
            cat = st.selectbox("Available Trained Categories", options=ready_cats, index=ready_cats.index(cat))
            st.session_state["demo_sel_cat"] = cat
            unavail = [c for c in ALL_CATEGORIES if c not in ready_cats]
            st.caption(f"Unavailable (not trained locally): {', '.join(unavail[:6])} ({len(unavail)} total)")
        elif step == 2:
            st.markdown("#### Step 2 — Select AI Model")
            avail_models = [m for m in ("PatchCore", "Autoencoder") if is_model_artifact_ready(cat, m)]
            cur_m = st.session_state.get("demo_sel_model", avail_models[0])
            if cur_m not in avail_models:
                cur_m = avail_models[0]
            sel_m = st.radio(f"Trained Models for {cat}", options=avail_models, index=avail_models.index(cur_m), horizontal=True)
            st.session_state["demo_sel_model"] = sel_m
        elif step == 3:
            st.markdown("#### Step 3 — Choose Normal Sample")
            g_idx = st.selectbox(
                "Normal Test Image",
                options=list(range(len(good_recs))),
                index=min(st.session_state.get("demo_sel_good_idx", 0), len(good_recs) - 1),
                format_func=lambda i: f"good / {good_recs[i].image_path.name}",
            )
            st.session_state["demo_sel_good_idx"] = g_idx
            st.image(load_thumbnail_rgb(str(good_recs[g_idx].image_path), 280), caption="Selected Normal Sample", width=260)
        elif step == 4:
            st.markdown("#### Step 4 — Choose Defective Sample")
            d_idx = st.selectbox(
                "Defective Test Image",
                options=list(range(len(defect_recs))),
                index=min(st.session_state.get("demo_sel_def_idx", 0), len(defect_recs) - 1),
                format_func=lambda i: f"{defect_recs[i].defect_type} / {defect_recs[i].image_path.name}",
            )
            st.session_state["demo_sel_def_idx"] = d_idx
            st.image(load_thumbnail_rgb(str(defect_recs[d_idx].image_path), 280), caption="Selected Defective Sample", width=260)
        elif step == 5:
            st.markdown("#### Step 5 — Run Inspection")
            sel_m = st.session_state.get("demo_sel_model", "PatchCore")
            g_idx = min(st.session_state.get("demo_sel_good_idx", 0), len(good_recs) - 1)
            d_idx = min(st.session_state.get("demo_sel_def_idx", 0), len(defect_recs) - 1)
            st.write(
                f"**Category:** `{cat}` · **Model:** `{sel_m}` · "
                f"**Normal:** `{good_recs[g_idx].image_path.name}` · "
                f"**Defective:** `{defect_recs[d_idx].defect_type}/{defect_recs[d_idx].image_path.name}`"
            )
            if st.button("Run Real Side-by-Side Inspection", type="primary", width="stretch"):
                with st.spinner(f"Loading {sel_m} & executing real inference..."):
                    predictor = get_predictor()
                    r_good = predictor.predict_image(good_recs[g_idx].image_path, cat, sel_m)
                    r_def = predictor.predict_image(defect_recs[d_idx].image_path, cat, sel_m)
                    st.session_state["demo_results"] = {"type": "A", "good": r_good, "defect": r_def}
                    st.session_state["demo_screen"] = "results"
                    st.rerun()
    else:
        if step == 1:
            st.markdown("#### Step 1 — Select Category")
            cat = st.selectbox("Available Trained Categories", options=ready_cats, index=ready_cats.index(cat))
            st.session_state["demo_sel_cat"] = cat
        elif step == 2:
            st.markdown("#### Step 2 — Choose Test Sample")
            all_test = defect_recs + good_recs
            idx = st.selectbox(
                "Select MVTec AD Sample",
                options=list(range(len(all_test))),
                index=min(st.session_state.get("demo_sel_sample_idx", 0), len(all_test) - 1),
                format_func=lambda i: f"{all_test[i].defect_type} / {all_test[i].image_path.name}",
            )
            st.session_state["demo_sel_sample_idx"] = idx
            st.image(load_thumbnail_rgb(str(all_test[idx].image_path), 280), caption=f"Selected: {all_test[idx].defect_type}", width=260)
        elif step == 3:
            all_test = defect_recs + good_recs
            idx = min(st.session_state.get("demo_sel_sample_idx", 0), len(all_test) - 1)
            rec = all_test[idx]
            st.markdown(f"#### Step 3 — Execute Real {card['title']}")
            st.write(f"**Category:** `{cat}` · **Sample:** `{rec.defect_type}/{rec.image_path.name}`")
            if st.button("Run Real Model Demo", type="primary", width="stretch"):
                with st.spinner("Loading model & executing real inference..."):
                    predictor = get_predictor()
                    if demo_id == "B":
                        res = predictor.predict_image(rec.image_path, cat, "Autoencoder")
                        st.session_state["demo_results"] = {"type": "B", "res": res, "cat": cat}
                    elif demo_id == "C":
                        res = predictor.predict_image(rec.image_path, cat, "PatchCore")
                        st.session_state["demo_results"] = {"type": "C", "res": res, "cat": cat}
                    else:
                        ae_res = predictor.predict_image(rec.image_path, cat, "Autoencoder") if is_model_artifact_ready(cat, "Autoencoder") else None
                        pc_res = predictor.predict_image(rec.image_path, cat, "PatchCore") if is_model_artifact_ready(cat, "PatchCore") else None
                        st.session_state["demo_results"] = {
                            "type": "D",
                            "ae": ae_res,
                            "pc": pc_res,
                            "mask_path": rec.mask_path,
                            "defect_type": rec.defect_type,
                        }
                    st.session_state["demo_screen"] = "results"
                    st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    b1, b2, _ = st.columns([1.0, 1.0, 3.0])
    with b1:
        st.button("← Back", width="stretch", disabled=(step <= 1), on_click=_set_demo_step_cb, args=(step - 1,))
    with b2:
        st.button("Next →", width="stretch", disabled=(step >= len(steps)), on_click=_set_demo_step_cb, args=(step + 1,))


def _render_screen_results() -> None:
    payload = st.session_state.get("demo_results")
    if not payload:
        st.session_state["demo_screen"] = "choose"
        return

    r_type = payload["type"]
    h_l, h_r1, h_r2 = st.columns([3.0, 1.2, 1.2])
    with h_l:
        st.subheader(f"Demonstration {r_type} — Live Results")
    with h_r1:
        st.button("Run Again (Modify)", width="stretch", on_click=_set_demo_screen_cb, args=("guided",))
    with h_r2:
        st.button("Another Demo", type="primary", width="stretch", on_click=_reset_demo_cb)

    if r_type == "A":
        r_good = payload["good"]
        r_def = payload["defect"]
        col_n, col_d = st.columns(2, gap="medium")
        for col, title, res in ((col_n, "Normal Sample", r_good), (col_d, "Defective Sample", r_def)):
            with col:
                st.markdown(f'<div class="glass-panel"><h4>{title}</h4>', unsafe_allow_html=True)
                render_status_badge(res.status)
                m1, m2, m3 = st.columns(3)
                m1.metric("Score", f"{res.anomaly_score:.5f}")
                m2.metric("Threshold", f"{res.threshold:.5f}")
                m3.metric("Time", f"{res.processing_time_ms:.1f} ms")

                v1, v2, v3 = st.columns(3)
                v1.image(res.original_rgb, caption="Original", width="stretch")
                v2.image(res.heatmap_rgb, caption="Heatmap", width="stretch")
                v3.image(res.overlay_rgb, caption="Overlay", width="stretch")

                obs, why, where = _explain_prediction(res)
                st.markdown(f"- **Observed:** {obs}\n- **Why:** {why}\n- **Where:** {where}")
                st.markdown("</div>", unsafe_allow_html=True)

    elif r_type == "B":
        res = payload["res"]
        cat = payload["cat"]
        st.markdown(
            """
            <div class="pipeline-bar">
                <span class="pipe-node">Input Image</span> →
                <span class="pipe-node">5-Stage Encoder</span> →
                <span class="pipe-node">Latent Bottleneck</span> →
                <span class="pipe-node">Bilinear Decoder</span> →
                <span class="pipe-node">Reconstructed Image</span> →
                <span class="pipe-node">0.7·MSE + 0.3·L1 Error</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_status_badge(res.status)
        m1, m2, m3 = st.columns(3)
        m1.metric("Reconstruction Score", f"{res.anomaly_score:.5f}")
        m2.metric("Calibrated Threshold", f"{res.threshold:.5f}")
        m3.metric("Inference Time", f"{res.processing_time_ms:.1f} ms")

        c1, c2, c3, c4 = st.columns(4)
        c1.image(res.original_rgb, caption="Original Input", width="stretch")
        c2.image(res.reconstructed_rgb, caption="AE Reconstruction", width="stretch")
        c3.image(res.heatmap_rgb, caption="Reconstruction Error Heatmap", width="stretch")
        c4.image(res.overlay_rgb, caption="Overlay", width="stretch")

        ae_meta = json.loads((AUTOENCODER_ARTIFACTS_DIR / cat / "metadata.json").read_text(encoding="utf-8"))
        st.caption(
            f"Saved Autoencoder config (`{cat}`): {ae_meta['config']['image_size']}×{ae_meta['config']['image_size']}, "
            f"{ae_meta['training_params']['epochs_completed']} epochs, best_val_loss={ae_meta['best_val_loss']:.6f}."
        )

    elif r_type == "C":
        res = payload["res"]
        cat = payload["cat"]
        st.markdown(
            """
            <div class="pipeline-bar">
                <span class="pipe-node">Input Image</span> →
                <span class="pipe-node">ResNet18 (layer2+3)</span> →
                <span class="pipe-node">384-D Patch Embeddings</span> →
                <span class="pipe-node">Normal Memory Bank</span> →
                <span class="pipe-node">L2 Nearest-Neighbour</span> →
                <span class="pipe-node">Anomaly Score</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        pc_meta = json.loads((PATCHCORE_ARTIFACTS_DIR / cat / "metadata.json").read_text(encoding="utf-8"))
        render_status_badge(res.status)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("PatchCore Score", f"{res.anomaly_score:.5f}")
        m2.metric("Threshold", f"{res.threshold:.5f}")
        m3.metric("Memory Bank Patches", f"{pc_meta['memory_bank_shape'][0]:,}")
        m4.metric("Inference Time", f"{res.processing_time_ms:.1f} ms")

        c1, c2, c3 = st.columns(3)
        c1.image(res.original_rgb, caption="Original Input", width="stretch")
        c2.image(res.heatmap_rgb, caption="Nearest-Neighbour Distance Map", width="stretch")
        c3.image(res.annotated_regions_rgb, caption="Localized Anomaly Regions", width="stretch")

    else:
        ae = payload.get("ae")
        pc = payload.get("pc")
        mask_path = payload.get("mask_path")
        ref = pc or ae

        st.info(
            "**Color Legend:** Cool Blue = Normal low anomaly intensity | Green/Yellow = Moderate deviation | "
            "Bright Red = High anomaly intensity. **Ground-Truth Mask** (human annotation) is distinct from **Model Predictions**."
        )

        alpha = st.slider("Interactive Overlay Opacity (α)", 0.1, 0.85, 0.45, 0.05)
        cols = st.columns(5)
        cols[0].image(ref.original_rgb, caption=f"Original ({payload['defect_type']})", width="stretch")
        if mask_path and mask_path.is_file():
            gt_thumb = load_thumbnail_rgb(str(mask_path), ref.original_rgb.shape[1])
            cols[1].image(gt_thumb, caption="Ground-Truth Mask (Human Label)", width="stretch")
        else:
            cols[1].info("No GT Mask (Normal sample)")

        if ae:
            cols[2].image(ae.heatmap_rgb, caption=f"Autoencoder Heatmap ({ae.anomaly_score:.4f})", width="stretch")
        else:
            cols[2].info("Autoencoder unavailable")

        if pc:
            cols[3].image(pc.heatmap_rgb, caption=f"PatchCore Heatmap ({pc.anomaly_score:.4f})", width="stretch")
        else:
            cols[3].info("PatchCore unavailable")

        dyn_overlay = overlay_heatmap_on_image(ref.original_rgb, ref.heatmap_rgb, ref.normalized_map, alpha=alpha)
        cols[4].image(dyn_overlay, caption=f"{ref.model_name} Overlay (α={alpha:.2f})", width="stretch")


def render_live_demo_page(_predictor, default_category: str) -> None:
    render_page_banner(
        "Live Demo Centre",
        "Guided, interactive demonstrations powered exclusively by real trained models and MVTec AD test images.",
        group="INSPECTION",
    )

    screen = st.session_state.get("demo_screen", "choose")
    if screen == "choose" or "demo_id" not in st.session_state:
        _render_screen_choose()
    elif screen == "guided":
        _render_screen_guided()
    else:
        _render_screen_results()
