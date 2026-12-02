"""Main Streamlit entry point for LUMINA VISION OS (Top Navigation & Dark Titanium Theme)."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Speed optimization: prevent Matplotlib from scanning all Windows fonts on every turn
mpl_dir = PROJECT_ROOT / ".cache" / "matplotlib"
mpl_dir.mkdir(parents=True, exist_ok=True)
os.environ["MPLCONFIGDIR"] = str(mpl_dir)
os.environ["OMP_NUM_THREADS"] = "4"
os.environ["MKL_NUM_THREADS"] = "4"

import streamlit as st

from app.services.cache_service import get_database, is_model_artifact_ready
from app.styles.theme import inject_industrial_theme
from src.utils.config import ALL_CATEGORIES

NAV_GROUPS: Dict[str, List[Tuple[str, str]]] = {
    "OVERVIEW": [("📊", "Dashboard")],
    "INSPECTION": [
        ("🔬", "Inspection Studio"),
        ("🌡️", "Anomaly Visualization"),
        ("🎬", "Live Demo Centre"),
    ],
    "AI INTELLIGENCE": [
        ("🧠", "AI Model Explorer"),
        ("📈", "Performance Analytics"),
    ],
    "DATA": [
        ("🗂️", "Dataset Explorer"),
        ("📜", "Inspection History"),
    ],
    "SYSTEM": [("📘", "About & Documentation")],
}

PAGES: List[str] = [label for items in NAV_GROUPS.values() for _, label in items]

NAV_ITEMS: List[str] = [
    "Dashboard",
    "Inspection Studio",
    "Anomaly Visualization",
    "Live Demo Centre",
    "AI Intelligence",
    "Model Analytics",
    "Dataset Explorer",
    "Inspection History",
    "About & Documentation",
]

ROUTE_ALIASES: Dict[str, str] = {
    "AI Model Explorer": "AI Intelligence",
    "Performance Analytics": "Model Analytics",
    "About / Documentation": "About & Documentation",
}


def _render_top_navigation() -> tuple[str, str, str]:
    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = "Dashboard"

    cur_page = st.session_state["nav_page"]
    norm_page = ROUTE_ALIASES.get(cur_page, cur_page)
    if norm_page not in NAV_ITEMS:
        norm_page = "Dashboard"

    selected_category = st.session_state.get("studio_category", "bottle")
    if selected_category not in ALL_CATEGORIES:
        selected_category = "bottle"
    selected_model = st.session_state.get("studio_model", "PatchCore")

    # Sticky Top Navigation Container (Dark Titanium & Obsidian Glass)
    with st.container(key="lumina_top_navbar"):
        c_brand, c_nav, c_telemetry = st.columns([1.25, 7.55, 1.2], vertical_alignment="center")

        with c_brand:
            st.markdown(
                """
                <div class="top-nav-brand">
                    <svg width="32" height="32" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <rect x="2" y="2" width="32" height="32" rx="10" fill="#121826" stroke="#6366f1" stroke-width="1.8"/>
                        <circle cx="18" cy="18" r="8" stroke="#818cf8" stroke-width="1.6" stroke-dasharray="3 3"/>
                        <circle cx="18" cy="18" r="3.2" fill="#6366f1"/>
                        <line x1="18" y1="4" x2="18" y2="9" stroke="#6366f1" stroke-width="1.5"/>
                        <line x1="18" y1="27" x2="18" y2="32" stroke="#6366f1" stroke-width="1.5"/>
                        <line x1="4" y1="18" x2="9" y2="18" stroke="#6366f1" stroke-width="1.5"/>
                        <line x1="27" y1="18" x2="32" y2="18" stroke="#6366f1" stroke-width="1.5"/>
                    </svg>
                    <div>
                        <div style="display:flex;align-items:center;">
                            <span class="top-nav-brand-title">LUMINA VISION</span>
                            <span class="top-nav-brand-badge">OS</span>
                        </div>
                        <div class="top-nav-brand-sub">Industrial Precision AI</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with c_nav:
            selected = st.pills(
                "Navigation Menu",
                options=NAV_ITEMS,
                default=norm_page,
                label_visibility="collapsed",
                key="lumina_top_nav_pills",
            )
            if selected and selected != st.session_state.get("nav_page"):
                st.session_state["nav_page"] = selected
                st.rerun()

        with c_telemetry:
            st.markdown(
                """
                <div class="top-nav-telemetry">
                    <span class="telemetry-chip pulse" title="All detection pipelines operational">
                        <span class="pulse-dot"></span>
                        <strong>LIVE & READY</strong>
                    </span>
                    <span class="telemetry-chip profile" title="Quality Assurance Operator">
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" style="vertical-align:middle;margin-right:2px;">
                            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                            <circle cx="12" cy="7" r="4"></circle>
                        </svg>
                        <span>QA Lead</span>
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    return st.session_state["nav_page"], selected_category, selected_model


def main() -> None:
    st.set_page_config(
        page_title="LUMINA VISION OS · Industrial Visual Inspection",
        page_icon="🔬",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_industrial_theme()
    page, selected_category, selected_model = _render_top_navigation()

    # Normalize aliases
    norm_page = ROUTE_ALIASES.get(page, page)

    if norm_page == "Dashboard":
        from app.pages.dashboard import render_dashboard_page

        render_dashboard_page(get_database(), None, selected_category, selected_model)
    elif norm_page == "Inspection Studio":
        from app.pages.inspection import render_inspection_page

        render_inspection_page(get_database(), None, selected_category, selected_model)
    elif norm_page == "Anomaly Visualization":
        from app.pages.visualization import render_visualization_page

        render_visualization_page()
    elif norm_page == "Live Demo Centre":
        from app.pages.live_demo import render_live_demo_page

        render_live_demo_page(None, selected_category)
    elif norm_page in ("AI Intelligence", "AI Model Explorer"):
        from app.pages.comparison import render_comparison_page

        render_comparison_page(selected_category, predictor=None)
    elif norm_page in ("Model Analytics", "Performance Analytics"):
        from app.pages.analytics import render_analytics_page

        render_analytics_page(selected_category)
    elif norm_page == "Dataset Explorer":
        from app.pages.dataset_explorer import render_dataset_explorer_page

        render_dataset_explorer_page(selected_category, predictor=None)
    elif norm_page == "Inspection History":
        from app.pages.history import render_history_page

        render_history_page(get_database())
    elif norm_page in ("About & Documentation", "About / Documentation"):
        from app.pages.about import render_about_page

        render_about_page()
    else:
        from app.pages.dashboard import render_dashboard_page

        render_dashboard_page(get_database(), None, selected_category, selected_model)


if __name__ == "__main__":
    main()
