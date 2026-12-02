"""DATA / Dataset Explorer — Cached Inventory, Thumbnails & Lazy Loading (v2.1)."""

from __future__ import annotations

import numpy as np
import streamlit as st

from app.components.ui_helpers import render_empty_state, render_page_banner
from app.services.cache_service import (
    get_category_scan,
    get_dataset_statistics_df,
    get_downloaded_categories,
    get_model_availability_map,
    load_thumbnail_rgb,
)
from src.utils.config import ALL_CATEGORIES, CATEGORY_AUGMENTATION_POLICY


@st.cache_data(ttl=120, show_spinner=False)
def _cached_aug_previews(image_path_str: str, category: str):
    from src.data.augmentation import CategoryAwareAugmentor

    thumb = load_thumbnail_rgb(image_path_str, max_size=320)
    aug = CategoryAwareAugmentor(category, enabled=True)
    np.random.seed(42)
    return np.asarray(thumb), np.asarray(aug(thumb)), np.asarray(aug(thumb))


def render_dataset_explorer_page(default_category: str, predictor=None) -> None:
    render_page_banner(
        "Dataset Explorer",
        "Inspect all 15 MVTec AD object and texture categories, local dataset availability, trained artifact status, ground-truth masks, and safe augmentations.",
        group="DATA",
    )

    stats_df = get_dataset_statistics_df().copy()
    model_avail = get_model_availability_map()

    stats_df["trained_autoencoder"] = stats_df["category"].map(
        lambda c: "Trained" if "Autoencoder" in model_avail.get(c, []) else "Not Trained"
    )
    stats_df["trained_patchcore"] = stats_df["category"].map(
        lambda c: "Trained" if "PatchCore" in model_avail.get(c, []) else "Not Trained"
    )
    stats_df["val_split_15pct"] = stats_df["train_good"].map(
        lambda n: max(1, int(round(n * 0.15))) if n > 0 else 0
    )
    stats_df["train_split_85pct"] = stats_df["train_good"] - stats_df["val_split_15pct"]

    type_filter = st.radio(
        "Filter by Category Type",
        options=["All (15)", "Object Categories (10)", "Texture Categories (5)"],
        horizontal=True,
    )
    view_df = stats_df
    if type_filter.startswith("Object"):
        view_df = view_df[view_df["type"] == "object"]
    elif type_filter.startswith("Texture"):
        view_df = view_df[view_df["type"] == "texture"]

    st.subheader("MVTec AD Category Coverage & Training Status")
    st.dataframe(
        view_df[
            [
                "category",
                "type",
                "available",
                "train_split_85pct",
                "val_split_15pct",
                "test_good",
                "test_defect",
                "defect_classes",
                "trained_autoencoder",
                "trained_patchcore",
                "dimensions",
            ]
        ],
        width="stretch",
        hide_index=True,
    )

    available = get_downloaded_categories()
    if not available:
        render_empty_state(
            "No MVTec AD Categories Downloaded Locally",
            "Run `python scripts/download_mvtec.py --category bottle` to set up the Bottle starter category.",
        )
        return

    st.markdown("---")
    selected_cat = st.selectbox(
        "Explore Available Category",
        options=available,
        index=available.index(default_category) if default_category in available else 0,
    )

    deep_check = st.button("Run Deep File Integrity Check", key="verify_ds_btn")
    records, summary = get_category_scan(selected_cat, verify_images=deep_check)

    val_count = max(1, int(round(summary.train_good_count * 0.15))) if summary.train_good_count > 0 else 0
    train_count = summary.train_good_count - val_count

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Train Normal (85%)", train_count)
    m2.metric("Val Normal (15%)", val_count)
    m3.metric("Test Normal", summary.test_good_count)
    m4.metric("Test Defective", summary.test_defect_count)
    m5.metric("Defect Classes", len(summary.defect_types))

    if summary.corrupted_files:
        st.error(f"Corrupted files detected: {len(summary.corrupted_files)}")

    train_good = [r for r in records if r.split == "train" and r.is_valid]
    test_good = [r for r in records if r.split == "test" and r.label == 0 and r.is_valid]
    test_defects = [r for r in records if r.split == "test" and r.label == 1 and r.is_valid]

    st.subheader("Sample Image Gallery & Ground-Truth Masks (Thumbnails)")
    if train_good and test_good:
        g_cols = st.columns(4)
        for idx, rec in enumerate(train_good[:2]):
            g_cols[idx].image(load_thumbnail_rgb(str(rec.image_path)), caption=f"Train Good: {rec.image_path.name}", width="stretch")
        for idx, rec in enumerate(test_good[:2]):
            g_cols[idx + 2].image(load_thumbnail_rgb(str(rec.image_path)), caption=f"Test Good: {rec.image_path.name}", width="stretch")

    if test_defects:
        defect_types = sorted({r.defect_type for r in test_defects})
        chosen_dt = st.selectbox("Inspect Defect Subclass & Mask", options=defect_types)
        matching = [r for r in test_defects if r.defect_type == chosen_dt]
        sample = matching[0]
        d1, d2 = st.columns(2)
        d1.image(load_thumbnail_rgb(str(sample.image_path), 420), caption=f"Defective Test ({chosen_dt} / {sample.image_path.name})", width="stretch")
        if sample.mask_path and sample.mask_path.is_file():
            d2.image(load_thumbnail_rgb(str(sample.mask_path), 420), caption=f"Ground-Truth Mask ({sample.mask_path.name})", width="stretch")
        else:
            d2.info("No ground-truth mask available for this sample.")

    st.markdown("---")
    st.subheader("Category-Aware Training Augmentation Policy")
    policy = CATEGORY_AUGMENTATION_POLICY.get(selected_cat)
    if policy:
        st.info(
            f"**Policy for `{selected_cat}`:** HFlip={policy.allow_horizontal_flip}, "
            f"VFlip={policy.allow_vertical_flip}, MaxRot=±{policy.max_rotation_degrees}°, "
            f"Translate={policy.allow_translation}, Zoom={policy.allow_zoom}. — *{policy.rationale}*"
        )
        if train_good:
            orig_arr, aug1_arr, aug2_arr = _cached_aug_previews(str(train_good[0].image_path), selected_cat)
            a1, a2, a3 = st.columns(3)
            a1.image(orig_arr, caption="Original Training Image", width="stretch")
            a2.image(aug1_arr, caption="Augmented Variant #1", width="stretch")
            a3.image(aug2_arr, caption="Augmented Variant #2", width="stretch")
