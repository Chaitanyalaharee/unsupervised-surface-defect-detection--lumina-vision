"""Bespoke Titanium & Obsidian Precision Theme for LUMINA INDUSTRIAL VISION OS (v3.0)."""

from __future__ import annotations

import streamlit as st
from app.styles.tokens import DESIGN_TOKENS as T

INDUSTRIAL_CSS = f"""
<style>
    /* ==========================================================================
       GLOBAL CANVAS & TYPOGRAPHY
       ========================================================================== */
    .stApp {{
        background: radial-gradient(120% 70% at 50% -10%, rgba(99, 102, 241, 0.14) 0%, rgba(13, 17, 26, 0.96) 50%, {T['bg_canvas']} 100%) !important;
        color: {T['text_primary']} !important;
        font-family: {T['font_sans']} !important;
    }}

    /* Sleek Custom Scrollbars */
    ::-webkit-scrollbar {{
        width: 6px;
        height: 6px;
    }}
    ::-webkit-scrollbar-track {{
        background: {T['bg_canvas']};
    }}
    ::-webkit-scrollbar-thumb {{
        background: rgba(99, 102, 241, 0.28);
        border-radius: 4px;
    }}
    ::-webkit-scrollbar-thumb:hover {{
        background: rgba(99, 102, 241, 0.55);
    }}

    /* ==========================================================================
       PRECISION COMMAND BAR (TOP NAVIGATION HEADER)
       ========================================================================== */
    .top-command-bar {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.75rem;
        background: rgba(16, 22, 34, 0.82);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid {T['border_subtle']};
        border-radius: {T['radius_md']};
        padding: 0.65rem 1.15rem;
        margin-bottom: 1.1rem;
        box-shadow: {T['shadow_card']};
        position: relative;
        overflow: hidden;
    }}
    .top-command-bar::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent 0%, rgba(99, 102, 241, 0.6) 50%, transparent 100%);
    }}
    .cmd-brand {{
        display: flex;
        align-items: center;
        gap: 0.65rem;
    }}
    .cmd-brand-title {{
        font-size: 0.92rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #ffffff;
        margin: 0;
        line-height: 1.1;
    }}
    .cmd-brand-sub {{
        font-size: 0.68rem;
        color: {T['accent_secondary']};
        font-family: {T['font_mono']};
        margin: 0.1rem 0 0 0;
        letter-spacing: 0.04em;
    }}
    .cmd-telemetry {{
        display: flex;
        align-items: center;
        gap: 0.5rem;
        flex-wrap: wrap;
    }}
    .telemetry-chip {{
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        background: rgba(13, 17, 26, 0.7);
        border: 1px solid {T['border_subtle']};
        border-radius: {T['radius_pill']};
        padding: 0.22rem 0.65rem;
        font-size: 0.73rem;
        color: {T['text_secondary']};
        font-family: {T['font_mono']};
    }}
    .telemetry-chip strong {{
        color: #ffffff;
    }}
    .telemetry-chip.pulse {{
        border-color: rgba(16, 185, 129, 0.4);
        background: rgba(16, 185, 129, 0.08);
        color: #6ee7b7;
    }}
    .telemetry-chip.accent {{
        border-color: rgba(99, 102, 241, 0.45);
        background: rgba(99, 102, 241, 0.12);
        color: #c7d2fe;
    }}
    .pulse-dot {{
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #10b981;
        box-shadow: 0 0 8px #10b981;
        display: inline-block;
        animation: pulseAnimation 2s infinite ease-in-out;
    }}

    /* ==========================================================================
       SIDEBAR & STREAMLIT HEADER REMOVAL (TOP NAVIGATION MODE)
       ========================================================================== */
    section[data-testid="stSidebar"],
    [data-testid="collapsedControl"] {{
        display: none !important;
    }}

    /* Completely hide Streamlit default header and toolbars to prevent any overlap */
    header[data-testid="stHeader"] {{
        display: none !important;
        height: 0 !important;
        min-height: 0 !important;
        visibility: hidden !important;
        padding: 0 !important;
    }}
    [data-testid="stToolbar"] {{
        display: none !important;
    }}
    [data-testid="stDecoration"] {{
        display: none !important;
    }}

    /* Main Container — with clearance for the fixed top navbar */
    .block-container {{
        max-width: 1440px !important;
        padding-top: 4.2rem !important;
        padding-bottom: 3.5rem !important;
        margin: 0 auto !important;
        overflow: visible !important;
    }}

    /* ==========================================================================
       FIXED STICKY TOP NAVIGATION BAR (FULL VIEWPORT WIDTH, ZERO CLIP)
       ========================================================================== */
    div.st-key-lumina_top_navbar {{
        position: fixed !important;
        top: 0 !important;
        left: 0 !important;
        right: 0 !important;
        width: 100vw !important;
        z-index: 999999 !important;
        background: rgba(7, 9, 14, 0.96) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
        box-shadow: 0 4px 24px rgba(0, 0, 0, 0.7) !important;
        padding: 0.42rem 1.25rem !important;
        margin: 0 !important;
    }}

    div.st-key-lumina_top_navbar > div[data-testid="stHorizontalBlock"] {{
        max-width: 1440px !important;
        margin: 0 auto !important;
        align-items: center !important;
    }}

    .top-nav-brand {{
        display: flex;
        align-items: center;
        gap: 0.60rem;
        white-space: nowrap;
    }}
    .top-nav-brand-title {{
        font-size: 0.98rem;
        font-weight: 800;
        letter-spacing: 0.05em;
        color: #ffffff;
        margin: 0;
        line-height: 1.1;
    }}
    .top-nav-brand-badge {{
        font-size: 0.65rem;
        font-weight: 800;
        color: #818cf8;
        background: rgba(99, 102, 241, 0.18);
        border: 1px solid rgba(99, 102, 241, 0.35);
        padding: 0.08rem 0.35rem;
        border-radius: 4px;
        margin-left: 0.25rem;
        vertical-align: middle;
    }}
    .top-nav-brand-sub {{
        font-size: 0.65rem;
        color: #818cf8;
        font-family: {T['font_mono']};
        margin: 0.08rem 0 0 0;
        letter-spacing: 0.03em;
    }}

    /* Horizontal Navigation Pills (Dark Obsidian & Indigo Glow) */
    div[data-testid="stPills"] {{
        display: flex !important;
        flex-wrap: nowrap !important;
        gap: 0.20rem !important;
        justify-content: center !important;
        align-items: center !important;
    }}
    div[data-testid="stPills"] button {{
        background: rgba(16, 22, 34, 0.85) !important;
        color: #94a3b8 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        font-size: 0.77rem !important;
        font-weight: 500 !important;
        padding: 0.28rem 0.48rem !important;
        border-radius: 6px !important;
        min-height: 1.85rem !important;
        white-space: nowrap !important;
        transition: all {T['transition_fast']} !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3) !important;
    }}
    div[data-testid="stPills"] button:hover {{
        color: #ffffff !important;
        background: rgba(99, 102, 241, 0.20) !important;
        border-color: rgba(99, 102, 241, 0.45) !important;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.25) !important;
    }}
    div[data-testid="stPills"] button[aria-selected="true"] {{
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.38) 0%, rgba(129, 140, 248, 0.20) 100%) !important;
        color: #ffffff !important;
        border: 1px solid #818cf8 !important;
        border-bottom: 2px solid #818cf8 !important;
        font-weight: 700 !important;
        box-shadow: 0 0 16px rgba(99, 102, 241, 0.35) !important;
    }}

    .top-nav-telemetry {{
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 0.35rem;
        white-space: nowrap;
    }}

    /* Telemetry & User Menu Chips on Right */
    .telemetry-chip.profile {{
        background: rgba(16, 22, 34, 0.8);
        border: 1px solid rgba(255, 255, 255, 0.10);
        color: #e2e8f0;
        font-size: 0.75rem;
    }}

    /* ==========================================================================
       TITANIUM HERO & PAGE HEADERS
       ========================================================================== */
    .hero-card {{
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.16) 0%, rgba(168, 85, 247, 0.08) 50%, {T['surface_card']} 100%);
        border: 1px solid {T['border_highlight']};
        border-radius: {T['radius_md']};
        padding: 1.3rem 1.6rem;
        margin-bottom: 1rem;
        box-shadow: {T['shadow_card']};
        position: relative;
        overflow: hidden;
        animation: fadeSlideIn 0.28s ease-out;
    }}
    .hero-card::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 2px;
        background: linear-gradient(90deg, {T['accent_primary']}, {T['accent_violet']}, transparent);
    }}
    .hero-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        background: rgba(99, 102, 241, 0.15);
        color: #c7d2fe;
        border: 1px solid rgba(99, 102, 241, 0.35);
        border-radius: {T['radius_pill']};
        padding: 0.2rem 0.75rem;
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 0.5rem;
        font-family: {T['font_mono']};
    }}
    .hero-headline {{
        font-size: 1.55rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #ffffff;
        margin: 0;
        line-height: 1.2;
    }}
    .hero-sub {{
        font-size: 0.92rem;
        color: {T['text_secondary']};
        margin: 0.4rem 0 0 0;
        line-height: 1.5;
    }}

    .page-banner {{
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.12) 0%, {T['surface_card']} 100%);
        border: 1px solid {T['border_subtle']};
        border-left: 3px solid {T['accent_primary']};
        border-radius: {T['radius_md']};
        padding: 0.95rem 1.25rem;
        margin-bottom: 1rem;
        box-shadow: {T['shadow_card']};
        animation: fadeSlideIn 0.25s ease-out;
    }}
    .page-title {{
        font-size: 1.32rem;
        font-weight: 800;
        letter-spacing: -0.01em;
        color: #ffffff;
        margin: 0;
    }}
    .page-subtitle {{
        font-size: 0.85rem;
        color: #94a3b8;
        margin: 0.25rem 0 0 0;
    }}

    .breadcrumbs {{
        font-size: 0.75rem;
        color: #64748b;
        margin-bottom: 0.45rem;
        font-family: {T['font_mono']};
    }}
    .breadcrumbs span.active {{
        color: {T['accent_secondary']};
        font-weight: 700;
    }}

    /* ==========================================================================
       METRIC & KPI CARDS (PRECISION TITANIUM)
       ========================================================================== */
    .kpi-card {{
        background: {T['surface_card']};
        border: 1px solid {T['border_subtle']};
        border-radius: {T['radius_md']};
        padding: 0.95rem 1.15rem;
        min-height: 104px;
        box-shadow: {T['shadow_card']};
        position: relative;
        overflow: hidden;
        transition: transform {T['transition_fast']}, border-color {T['transition_fast']};
        animation: fadeSlideIn 0.28s ease-out;
    }}
    .kpi-card::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 2px;
        background: linear-gradient(90deg, rgba(99, 102, 241, 0.5) 0%, transparent 100%);
    }}
    .kpi-card:hover {{
        transform: translateY(-2px);
        border-color: {T['border_highlight']};
        box-shadow: {T['shadow_elevated']};
    }}
    .kpi-label {{
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #94a3b8;
        margin-bottom: 0.35rem;
        font-family: {T['font_mono']};
    }}
    .kpi-value {{
        font-size: 1.55rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.02em;
        line-height: 1.15;
    }}
    .kpi-sub {{
        font-size: 0.75rem;
        color: {T['accent_secondary']};
        margin-top: 0.3rem;
        font-family: {T['font_mono']};
    }}

    /* Streamlit Default Metric Override */
    div[data-testid="stMetric"] {{
        background: {T['surface_card']} !important;
        border: 1px solid {T['border_subtle']} !important;
        padding: 0.75rem 0.95rem !important;
        border-radius: {T['radius_md']} !important;
        box-shadow: {T['shadow_card']} !important;
    }}
    div[data-testid="stMetric"] label {{
        color: #94a3b8 !important;
        font-size: 0.75rem !important;
        text-transform: uppercase !important;
        letter-spacing: 0.06em !important;
        font-family: {T['font_mono']} !important;
    }}
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {{
        color: #ffffff !important;
        font-weight: 800 !important;
        font-size: 1.25rem !important;
        overflow: visible !important;
        text-overflow: clip !important;
        white-space: normal !important;
        word-break: break-word !important;
    }}

    /* ==========================================================================
       PRODUCT CATEGORY CARDS (DASHBOARD GRID)
       ========================================================================== */
    .cat-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(185px, 1fr));
        gap: 0.85rem;
        margin: 0.9rem 0;
    }}
    .cat-card {{
        background: {T['surface_card']};
        border: 1px solid {T['border_subtle']};
        border-radius: {T['radius_md']};
        padding: 0.95rem 1.05rem;
        transition: all {T['transition_fast']};
        cursor: pointer;
        position: relative;
        overflow: hidden;
        box-shadow: {T['shadow_card']};
    }}
    .cat-card:hover {{
        transform: translateY(-3px);
        border-color: {T['border_active']};
        box-shadow: 0 10px 25px -5px rgba(99, 102, 241, 0.25);
    }}
    .cat-card.active {{
        border: 1.5px solid {T['accent_primary']};
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.16) 0%, {T['surface_card']} 100%);
        box-shadow: {T['glow_indigo']};
    }}
    .cat-icon {{
        font-size: 1.65rem;
        margin-bottom: 0.4rem;
        display: block;
    }}
    .cat-title {{
        font-size: 0.98rem;
        font-weight: 700;
        color: #ffffff;
        margin: 0 0 0.25rem 0;
        text-transform: capitalize;
    }}
    .cat-badge-wrap {{
        display: flex;
        gap: 0.35rem;
        margin-top: 0.45rem;
        flex-wrap: wrap;
    }}
    .cat-badge {{
        font-size: 0.66rem;
        font-weight: 600;
        padding: 0.18rem 0.5rem;
        border-radius: {T['radius_pill']};
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid {T['border_subtle']};
        color: #94a3b8;
        font-family: {T['font_mono']};
    }}
    .cat-badge.ready {{
        background: rgba(16, 185, 129, 0.12);
        color: #6ee7b7;
        border-color: rgba(16, 185, 129, 0.35);
    }}

    /* ==========================================================================
       INSPECTION VERDICT CARDS (PRECISION PASS/DEFECT)
       ========================================================================== */
    .verdict-box-pass {{
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.15) 0%, rgba(13, 17, 26, 0.95) 100%);
        border: 1.5px solid {T['status_normal_border']};
        border-radius: {T['radius_md']};
        padding: 1.25rem 1.35rem;
        margin-bottom: 1rem;
        box-shadow: {T['glow_emerald']};
        animation: scoreReveal 0.3s ease-out;
        position: relative;
    }}
    .verdict-box-defect {{
        background: linear-gradient(135deg, rgba(244, 63, 94, 0.18) 0%, rgba(13, 17, 26, 0.95) 100%);
        border: 1.5px solid {T['status_defect_border']};
        border-radius: {T['radius_md']};
        padding: 1.25rem 1.35rem;
        margin-bottom: 1rem;
        box-shadow: {T['glow_rose']};
        animation: scoreReveal 0.3s ease-out;
        position: relative;
    }}
    .verdict-box-mismatch {{
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.18) 0%, rgba(13, 17, 26, 0.95) 100%);
        border: 1.5px solid #f59e0b;
        border-radius: {T['radius_md']};
        padding: 1.25rem 1.35rem;
        margin-bottom: 1rem;
        box-shadow: 0 0 20px rgba(245, 158, 11, 0.35);
        animation: scoreReveal 0.3s ease-out;
        position: relative;
    }}
    .verdict-title {{
        font-size: 1.35rem;
        font-weight: 800;
        letter-spacing: 0.02em;
        margin: 0 0 0.35rem 0;
        line-height: 1.2;
    }}
    .verdict-sub {{
        font-size: 0.86rem;
        color: {T['text_secondary']};
        margin: 0;
        line-height: 1.45;
    }}

    .glass-panel {{
        background: {T['surface_card']};
        border: 1px solid {T['border_subtle']};
        border-radius: {T['radius_md']};
        padding: 1.1rem 1.25rem;
        box-shadow: {T['shadow_card']};
        margin-bottom: 0.85rem;
    }}

    /* ==========================================================================
       BUTTONS & FORM CONTROLS OVERRIDE
       ========================================================================== */
    div.stButton > button[kind="primary"] {{
        background: linear-gradient(135deg, {T['accent_primary']} 0%, {T['accent_primary_hover']} 100%) !important;
        color: #ffffff !important;
        border: 1px solid rgba(199, 210, 254, 0.35) !important;
        border-radius: {T['radius_sm']} !important;
        box-shadow: 0 4px 14px rgba(99, 102, 241, 0.38) !important;
        font-weight: 700 !important;
        letter-spacing: 0.02em !important;
        transition: all {T['transition_fast']} !important;
    }}
    div.stButton > button[kind="primary"]:hover {{
        box-shadow: 0 6px 20px rgba(99, 102, 241, 0.55) !important;
        transform: translateY(-1px) !important;
    }}

    div.stButton > button[kind="secondary"] {{
        background: rgba(16, 22, 34, 0.6) !important;
        color: {T['text_secondary']} !important;
        border: 1px solid {T['border_subtle']} !important;
        border-radius: {T['radius_sm']} !important;
        transition: all {T['transition_fast']} !important;
    }}
    div.stButton > button[kind="secondary"]:hover {{
        background: rgba(99, 102, 241, 0.12) !important;
        color: #ffffff !important;
        border-color: {T['border_highlight']} !important;
    }}

    /* Modern File Uploader styling */
    div[data-testid="stFileUploader"] {{
        background: rgba(16, 22, 34, 0.5) !important;
        border: 1.5px dashed rgba(99, 102, 241, 0.4) !important;
        border-radius: {T['radius_md']} !important;
        padding: 0.8rem !important;
        transition: border-color {T['transition_fast']} !important;
    }}
    div[data-testid="stFileUploader"]:hover {{
        border-color: {T['accent_secondary']} !important;
    }}

    /* Selectbox & Inputs */
    div[data-baseweb="select"] > div {{
        background: rgba(13, 17, 26, 0.75) !important;
        border: 1px solid {T['border_subtle']} !important;
        border-radius: {T['radius_sm']} !important;
        color: #ffffff !important;
    }}
    div[data-baseweb="select"] > div:hover {{
        border-color: {T['border_highlight']} !important;
    }}

    /* ==========================================================================
       ANIMATIONS
       ========================================================================== */
    @keyframes fadeSlideIn {{
        from {{ opacity: 0; transform: translateY(6px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes scoreReveal {{
        from {{ opacity: 0; transform: scale(0.97); }}
        to {{ opacity: 1; transform: scale(1); }}
    }}
    @keyframes pulseAnimation {{
        0%, 100% {{ transform: scale(1); opacity: 1; }}
        50% {{ transform: scale(1.3); opacity: 0.6; }}
    }}

    @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{
            animation-duration: 0.001ms !important;
            transition-duration: 0.001ms !important;
        }}
    }}
</style>
"""


def inject_industrial_theme() -> None:
    """Inject the LUMINA Precision Titanium & Obsidian OS design token CSS."""
    st.markdown(INDUSTRIAL_CSS, unsafe_allow_html=True)
