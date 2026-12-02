"""Reusable UI components for INDUSTRIAL AI VISION 2.0."""

from __future__ import annotations

import html
from typing import Optional, Sequence

import streamlit as st


def navigate_to(page_name: str) -> None:
    """Set target page in session state (use with on_click to avoid double reruns)."""
    st.session_state["nav_page"] = page_name


def render_breadcrumbs(group: str, page: str, detail: Optional[str] = None) -> None:
    """Render breadcrumb navigation path."""
    parts = [html.escape(group), f'<span class="active">{html.escape(page)}</span>']
    if detail:
        parts.append(html.escape(detail))
    st.markdown(f'<div class="breadcrumbs">{" / ".join(parts)}</div>', unsafe_allow_html=True)


def render_page_banner(title: str, subtitle: str, group: Optional[str] = None) -> None:
    """Render a consistent header banner with optional breadcrumb trail."""
    if group:
        render_breadcrumbs(group, title)
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    st.markdown(
        f"""
        <div class="page-banner">
            <p class="page-title">{safe_title}</p>
            <p class="page-subtitle">{safe_sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtext: str = "") -> None:
    """Render a glassmorphic metric card."""
    safe_label = html.escape(label)
    safe_val = html.escape(value)
    safe_sub = html.escape(subtext)
    sub_html = f'<div class="kpi-sub">{safe_sub}</div>' if safe_sub else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{safe_label}</div>
            <div class="kpi-value">{safe_val}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_badge(status: str) -> None:
    """Render NORMAL or POTENTIAL DEFECT pill badge."""
    if status == "NORMAL":
        st.markdown('<span class="badge-normal">NORMAL — PASS</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="badge-defect">POTENTIAL DEFECT — REVIEW</span>', unsafe_allow_html=True)


def render_step_progress(steps: Sequence[str], current_step: int) -> None:
    """Render a 7-step horizontal progress indicator (1-indexed)."""
    chips = []
    for idx, label in enumerate(steps, start=1):
        cls = "active" if idx == current_step else ("done" if idx < current_step else "")
        prefix = "✓ " if idx < current_step else f"{idx}. "
        chips.append(f'<div class="step-chip {cls}">{prefix}{html.escape(label)}</div>')
    st.markdown(f'<div class="stepper-wrap">{"".join(chips)}</div>', unsafe_allow_html=True)


def render_empty_state(title: str, message: str) -> None:
    """Render a clean, helpful empty state card."""
    st.markdown(
        f"""
        <div class="glass-panel">
            <strong style="color:#38bdf8;font-size:1.02rem;">{html.escape(title)}</strong>
            <p style="color:#94a3b8;margin:0.4rem 0 0 0;font-size:0.9rem;">{html.escape(message)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
