"""INSPECTION / Inspection Studio — Lazy Model Loading & Cached Exports (v2.1)."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Optional

import streamlit as st
from PIL import Image

from app.components.ui_helpers import (
    navigate_to,
    render_empty_state,
    render_page_banner,
    render_status_badge,
)
from app.services.cache_service import (
    get_cached_sample_image,
    get_category_test_samples,
    get_dashboard_snapshot,
    get_fast_test_samples,
    get_predictor,
    is_model_artifact_ready,
)
from src.data.image_validation import ImageValidationError, validate_and_load_image
from src.inference.compatibility import check_filename_compatibility
from src.utils.config import ALL_CATEGORIES, REPORTS_DIR


CATEGORY_ICONS = {
    "bottle": "🍾",
    "cable": "🔌",
    "capsule": "💊",
    "hazelnut": "🌰",
    "metal_nut": "🔩",
    "pill": "💊",
    "screw": "🪛",
    "toothbrush": "🪥",
    "transistor": "⚡",
    "zipper": "🤐",
    "carpet": "🧶",
    "grid": "▦",
    "leather": "🛋️",
    "tile": "🧱",
    "wood": "🪵",
    "custom_universal": "✨",
}


def _ensure_cached_exports(result, meta: dict, fallback_filename: str) -> tuple[bytes, bytes]:
    """Generate PDF and PNG bytes once per inspection_id instead of on every UI rerun."""
    insp_id = meta.get("inspection_id", "INSP-LOCAL")
    cache_key = f"export_cache_{insp_id}_{result.model_name}"
    if cache_key in st.session_state:
        return st.session_state[cache_key]

    from src.database.report_generator import generate_inspection_pdf

    pdf_bytes = generate_inspection_pdf(
        result=result,
        inspection_id=insp_id,
        inspection_date=meta.get("timestamp", ""),
        filename=meta.get("filename", fallback_filename),
        output_path=REPORTS_DIR / f"{insp_id}.pdf",
    )
    buf = io.BytesIO()
    Image.fromarray(result.overlay_rgb).save(buf, format="PNG")
    pair = (pdf_bytes, buf.getvalue())
    st.session_state[cache_key] = pair
    return pair


def render_inspection_page(
    db,
    _predictor,
    default_category: str,
    default_model: str,
) -> None:
    render_page_banner(
        "Inspection Studio",
        "Upload an image or select an MVTec AD sample, execute genuine model inference, and inspect localized anomaly heatmaps.",
        group="INSPECTION",
    )

    left_col, center_col, right_col = st.columns([1.05, 1.85, 1.1], gap="medium")

    with left_col:
        st.markdown("#### Inspection Setup")

        cur_cat = st.session_state.get("studio_category", default_category)
        cat_options = list(ALL_CATEGORIES) + ["custom_universal"]
        if cur_cat not in cat_options:
            cur_cat = "bottle"

        category = st.selectbox(
            "Product Category",
            options=cat_options,
            index=cat_options.index(cur_cat) if cur_cat in cat_options else 0,
            format_func=lambda c: "✨ Universal / Custom Object (Open-World AI)" if c == "custom_universal" else f"{CATEGORY_ICONS.get(c, '📦')} {c.replace('_', ' ').title()}",
            key="studio_category",
        )

        prev_cat = st.session_state.get("_prev_inspected_category")
        if prev_cat is not None and prev_cat != category:
            st.session_state.pop("studio_defect_filter", None)
            st.session_state.pop("studio_sample_idx", None)
            st.session_state["last_prediction"] = None
        st.session_state["_prev_inspected_category"] = category

        image_bytes: Optional[bytes] = None
        preview_img: Optional[Image.Image] = None
        filename = "sample.png"

        if category == "custom_universal":
            input_source = "Upload Image"
            st.info("✨ **Open-World Universal AI**: Upload ANY arbitrary physical object, electronic device, material, or tool (e.g. USB drive, circuit board, watch, gear, etc.). AI detects localized surface disruptions without category training.")
            uploaded = st.file_uploader(
                "Upload Image of Any Object (PNG, JPG, JPEG, WEBP, BMP, TIF)",
                type=["png", "jpg", "jpeg", "webp", "jfif", "avif", "bmp", "tif", "tiff"],
                key="studio_uploader",
            )
            if uploaded is not None:
                filename = uploaded.name
                image_bytes = uploaded.getvalue()

                from src.inference.compatibility import identify_image_category
                det_cat, det_conf, _ = identify_image_category(image_bytes)
                if det_cat in ALL_CATEGORIES and det_conf >= 0.85:
                    st.info(f"💡 **Benchmark Domain Model Available**: Recognized as `{det_cat.replace('_', ' ').title()}` ({det_conf*100:.1f}% confidence).")
                    if st.button(f"⚡ Switch to Calibrated {det_cat.replace('_', ' ').title()} Model", key="btn_univ_to_bench"):
                        st.session_state["studio_category"] = det_cat
                        st.rerun()

            model_name = "Universal-AI"
            is_ready = True
            st.caption("🟢 `Universal-AI (Open-World)` engine active & ready for arbitrary objects")
        else:
            input_source = st.radio(
                "Image Source",
                options=["Dataset Sample", "Upload Image"],
                horizontal=True,
                key="studio_input_mode",
            )

            if input_source == "Dataset Sample":
                all_recs = get_category_test_samples(category)
                if all_recs:
                    raw_defects = sorted(list({r.defect_type for r in all_recs}))
                    defect_types = ["good"] + [d for d in raw_defects if d != "good"] if "good" in raw_defects else raw_defects
                    
                    sel_defect = st.selectbox(
                        "Filter Condition",
                        options=["All Conditions"] + defect_types,
                        format_func=lambda d: "🟢 Normal (good)" if d == "good" else (f"🚨 Defect: {d}" if d != "All Conditions" else "🔍 All Conditions"),
                        key="studio_defect_filter",
                    )
                    filtered_recs = all_recs if sel_defect == "All Conditions" else [r for r in all_recs if r.defect_type == sel_defect]
                    if not filtered_recs:
                        filtered_recs = all_recs

                    sample_idx = st.selectbox(
                        "Choose Sample",
                        options=list(range(len(filtered_recs))),
                        format_func=lambda i: f"[{filtered_recs[i].defect_type}] {filtered_recs[i].image_path.name}",
                        key="studio_sample_idx",
                    )
                    chosen_rec = filtered_recs[sample_idx]
                    filename = chosen_rec.image_path.name
                    image_bytes, preview_img = get_cached_sample_image(chosen_rec.image_path)
                else:
                    st.info(f"No local samples for '{category}'. Use **Upload Image** instead.")
            else:
                uploaded = st.file_uploader(
                    "Upload Image (PNG, JPG, JPEG, WEBP, BMP, TIF)",
                    type=["png", "jpg", "jpeg", "webp", "jfif", "avif", "bmp", "tif", "tiff"],
                    key="studio_uploader",
                )
                if uploaded is not None:
                    filename = uploaded.name
                    image_bytes = uploaded.getvalue()

                    # Instant Deep-Domain Recognition
                    from src.inference.compatibility import identify_image_category
                    det_cat, det_conf, _ = identify_image_category(image_bytes, filename=filename)

                    last_auto = st.session_state.get("_last_auto_domain_file")
                    if last_auto != filename:
                        st.session_state["_last_auto_domain_file"] = filename
                        if det_cat != category:
                            if det_cat in ALL_CATEGORIES and det_conf >= 0.85:
                                st.session_state["studio_category"] = det_cat
                                st.rerun()
                            elif det_cat == "custom_universal":
                                st.session_state["studio_category"] = "custom_universal"
                                st.rerun()

                    if det_cat == category and category in ALL_CATEGORIES:
                        st.success(f"🎯 **Verified Object Domain**: `{category.replace('_', ' ').title()}` ({det_conf*100:.1f}% match)")
                    elif det_cat in ALL_CATEGORIES and det_cat != category:
                        st.info(f"💡 **Detected Domain**: `{det_cat.replace('_', ' ').title()}` ({det_conf*100:.1f}% match)")
                        if st.button(f"⚡ Switch Category to {det_cat.replace('_', ' ').title()}", key="btn_switch_cat"):
                            st.session_state["studio_category"] = det_cat
                            st.rerun()
                    elif det_cat == "custom_universal" and category != "custom_universal":
                        st.info("✨ **Detected Custom / Unseen Object**: Non-benchmark domain.")
                        if st.button("✨ Switch to Universal-AI Mode", key="btn_switch_univ"):
                            st.session_state["studio_category"] = "custom_universal"
                            st.rerun()

                    fn_warn = check_filename_compatibility(filename, category)
                    if fn_warn:
                        st.warning(f"⚠️ **Compatibility Advisory**: {fn_warn}")

            if category not in ALL_CATEGORIES and category != "custom_universal":
                st.error(f"⚠️ **Unsupported Domain**: '{category}' is outside the 15 calibrated MVTec AD benchmark domains.")

            model_name = st.selectbox(
                "AI Model Architecture",
                options=["PatchCore", "Autoencoder"],
                index=0 if default_model == "PatchCore" else 1,
                key="studio_model",
            )

            is_ready = is_model_artifact_ready(category, model_name)
            if is_ready:
                st.caption(f"🟢 `{model_name}` trained & ready for `{category}`")
            else:
                st.warning(f"No trained `{model_name}` artifacts for `{category}`.")

        if preview_img is None and image_bytes is not None:
            try:
                preview_img = validate_and_load_image(image_bytes, filename=filename)
            except ImageValidationError as exc:
                st.error(f"Invalid image: {exc}")
                preview_img = None

        if preview_img is not None:
            st.caption(f"✅ Image decoded & verified: `{preview_img.width}×{preview_img.height}` px")

        current_input_token = f"{category}_{filename}_{len(image_bytes) if image_bytes else 0}"
        if st.session_state.get("_last_input_token") != current_input_token:
            st.session_state["_last_input_token"] = current_input_token
            st.session_state["last_prediction"] = None

        inspect_clicked = st.button(
            "⚡ Run AI Inspection",
            type="primary",
            width="stretch",
            disabled=(preview_img is None),
            key="studio_run_btn",
        )

    if inspect_clicked and preview_img is not None and image_bytes is not None:
        from src.inference.predictor import ModelArtifactUnavailableError

        with st.spinner(f"Loading model & running {model_name} inference on {filename}..."):
            try:
                predictor = get_predictor()
                result = predictor.predict_image(
                    image_bytes,
                    category=category,
                    model_name=model_name,
                    filename=filename,
                    input_source=input_source,
                )
            except ImageValidationError as exc:
                st.error(f"Validation error: {exc}")
                return
            except ModelArtifactUnavailableError as exc:
                st.error(str(exc))
                return
            except Exception:
                st.error("Unexpected inference error. Verify saved model artifacts.")
                return

        insp_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        insp_id = db.insert_inspection(
            filename=filename,
            category=category,
            model_used=model_name,
            predicted_status=result.status,
            anomaly_score=result.anomaly_score,
            threshold=result.threshold,
            processing_time_ms=result.processing_time_ms,
            suspicious_regions_count=len(result.suspicious_regions),
            explanation=result.explanation,
            timestamp=insp_time,
        )
        get_dashboard_snapshot.clear()
        st.session_state["last_prediction"] = result
        st.session_state["last_inspection_meta"] = {
            "inspection_id": insp_id,
            "timestamp": insp_time,
            "filename": filename,
        }

    active_result = st.session_state.get("last_prediction")

    with center_col:
        st.markdown("#### Visual Results")
        if active_result is not None:
            if getattr(active_result, "compatibility_warning", None):
                st.warning(f"⚠️ **Compatibility Advisory**: {active_result.compatibility_warning}")

            view_options = ["Side-by-Side", "Overlay", "Heatmap", "Original", "Suspicious Regions"]
            if active_result.reconstructed_rgb is not None:
                view_options.append("Reconstructed")

            selected_view = st.radio(
                "View",
                options=view_options,
                horizontal=True,
                label_visibility="collapsed",
                key="studio_vis_mode",
            )

            if selected_view == "Side-by-Side":
                sb1, sb2 = st.columns(2)
                sb1.image(active_result.original_rgb, caption=f"Original ({filename})", width="stretch")
                sb2.image(active_result.overlay_rgb, caption=f"Anomaly Overlay (Score: {active_result.anomaly_score:.4f})", width="stretch")
            elif selected_view == "Original":
                st.image(active_result.original_rgb, caption="Original Image", width="stretch")
            elif selected_view == "Heatmap":
                st.image(active_result.heatmap_rgb, caption="Anomaly Heatmap", width="stretch")
            elif selected_view == "Overlay":
                st.image(active_result.overlay_rgb, caption="Heatmap Overlay", width="stretch")
            elif selected_view == "Suspicious Regions":
                st.image(
                    active_result.annotated_regions_rgb,
                    caption=f"Suspicious Regions ({len(active_result.suspicious_regions)})",
                    width="stretch",
                )
            elif selected_view == "Reconstructed" and active_result.reconstructed_rgb is not None:
                st.image(active_result.reconstructed_rgb, caption="Autoencoder Reconstruction", width="stretch")
        elif preview_img is not None:
            st.image(preview_img, caption=f"Input Preview: {filename} ({preview_img.width}×{preview_img.height})", width="stretch")
        else:
            render_empty_state(
                "Ready for Inspection",
                "Select a sample or upload an image on the left and click Run Inspection.",
            )

    with right_col:
        st.markdown("#### Inspection Summary")
        if active_result is not None:
            meta = st.session_state.get("last_inspection_meta", {})
            ratio = active_result.anomaly_score / max(active_result.threshold, 1e-8)
            
            # Glowing Industrial Verdict Card
            if "MISMATCH" in active_result.status:
                st.markdown(
                    f"""
                    <div class="verdict-box-mismatch">
                        <div style="font-family:'SF Mono', monospace; font-size:0.68rem; color:#f59e0b; letter-spacing:0.1em; text-transform:uppercase; margin-bottom:0.25rem;">⚠ EXPERIMENTAL · CATEGORY MISMATCH</div>
                        <div class="verdict-title" style="color:#f59e0b;">CATEGORY MISMATCH</div>
                        <p class="verdict-sub">Uploaded object does not structurally match the learned <strong>{active_result.category.replace('_', ' ').title()}</strong> baseline. Score <code>{active_result.anomaly_score:.4f}</code> reflects an <strong>out-of-distribution object</strong>, NOT confirmed physical damage.</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            elif active_result.status == "NORMAL":
                st.markdown(
                    f"""
                    <div class="verdict-box-pass">
                        <div style="font-family:'SF Mono', monospace; font-size:0.68rem; color:#34d399; letter-spacing:0.1em; text-transform:uppercase; margin-bottom:0.25rem;">● OPTICAL QA VERIFIED</div>
                        <div class="verdict-title" style="color:#34d399;">NORMAL — PASS</div>
                        <p class="verdict-sub">Surface integrity verified. Score <code>{active_result.anomaly_score:.4f}</code> is within normal baseline (<code>{active_result.threshold:.4f}</code>).</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"""
                    <div class="verdict-box-defect">
                        <div style="font-family:'SF Mono', monospace; font-size:0.68rem; color:#fb7185; letter-spacing:0.1em; text-transform:uppercase; margin-bottom:0.25rem;">▲ ANOMALY FLAG DETECTED</div>
                        <div class="verdict-title" style="color:#fb7185;">POTENTIAL DEFECT</div>
                        <p class="verdict-sub">Surface deviation identified. Score <code>{active_result.anomaly_score:.4f}</code> exceeds calibrated threshold (<code>{active_result.threshold:.4f}</code>, <strong>{ratio:.2f}x</strong>).</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
            eval_type_labels = {
                "VALID_CATEGORY": ("🟢 CALIBRATED BENCHMARK", "#34d399"),
                "UNSEEN_IMAGE": ("🔷 UNSEEN CUSTOM SAMPLE", "#818cf8"),
                "CATEGORY_MISMATCH": ("⚠️ CATEGORY MISMATCH", "#f59e0b"),
                "UNSUPPORTED_CATEGORY": ("🚨 UNSUPPORTED DOMAIN", "#f43f5e"),
            }
            eval_badge, eval_color = eval_type_labels.get(
                getattr(active_result, "evaluation_type", "VALID_CATEGORY"),
                ("INSPECTION", "#94a3b8"),
            )
            st.markdown(
                f"""<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                    <span style="font-size:0.75rem; color:#94a3b8; font-family:'SF Mono',monospace;">ID: <code>{meta.get('inspection_id', 'N/A')}</code></span>
                    <span style="font-size:0.72rem; color:{eval_color}; font-weight:700; font-family:'SF Mono',monospace; letter-spacing:0.04em;">{eval_badge}</span>
                </div>""",
                unsafe_allow_html=True,
            )
            st.caption(f"Domain: **{active_result.category.replace('_', ' ').title()}** · Model: **{active_result.model_name}**")

            m1, m2 = st.columns(2)
            m1.metric("Anomaly Score", f"{active_result.anomaly_score:.4f}")
            m2.metric("Threshold", f"{active_result.threshold:.4f}")

            m3, m4 = st.columns(2)
            m3.metric("Latency", f"{active_result.processing_time_ms:.1f} ms")
            m4.metric("Hotspots", str(len(active_result.suspicious_regions)))

            st.progress(min(max(ratio / 2.0, 0.02), 1.0), text=f"Score / Threshold: {ratio:.2f}x")
            st.write(active_result.explanation)
            st.markdown("</div>", unsafe_allow_html=True)

            pdf_bytes, png_bytes = _ensure_cached_exports(active_result, meta, filename)
            st.download_button(
                "📄 Download Audit Report (PDF)",
                data=pdf_bytes,
                file_name=f"{meta.get('inspection_id', 'inspection')}_report.pdf",
                mime="application/pdf",
                width="stretch",
                type="primary",
            )
            st.button(
                "🔍 Explore Interactive Pixel Map",
                width="stretch",
                on_click=navigate_to,
                args=("Anomaly Visualization",),
            )
        else:
            render_empty_state(
                "No Results Yet",
                "Prediction verdict, score, threshold, latency, and PDF/PNG exports will appear here.",
            )
