"""Bespoke design token system for LUMINA INDUSTRIAL VISION OS (Bespoke Precision Theme)."""

from __future__ import annotations

from typing import Dict

DESIGN_TOKENS: Dict[str, str] = {
    # Surfaces & Canvas (Titanium Slate & Obsidian Glass)
    "bg_canvas": "#07090e",
    "bg_canvas_alt": "#0d111a",
    "bg_sidebar": "#090c14",
    "surface_card": "rgba(16, 22, 34, 0.75)",
    "surface_elevated": "rgba(22, 30, 48, 0.85)",
    "surface_subtle": "rgba(13, 17, 26, 0.65)",
    "surface_glass": "rgba(255, 255, 255, 0.03)",

    # Brand & Precision Accents (Indigo Cobalt, Ultraviolet & Electric Mint)
    "accent_primary": "#6366f1",        # Indigo 500
    "accent_primary_hover": "#4f46e5",  # Indigo 600
    "accent_secondary": "#818cf8",      # Indigo 400
    "accent_violet": "#a855f7",         # Purple 500
    "accent_cyan": "#06b6d4",           # Precision Cyan
    "accent_amber": "#f59e0b",          # Industrial Calibration Amber

    # Semantic Status
    "status_normal": "#10b981",         # Emerald 500
    "status_normal_bg": "rgba(16, 185, 129, 0.12)",
    "status_normal_border": "rgba(16, 185, 129, 0.40)",
    "status_defect": "#f43f5e",         # Rose / Ruby 500
    "status_defect_bg": "rgba(244, 63, 94, 0.14)",
    "status_defect_border": "rgba(244, 63, 94, 0.45)",
    "status_warning": "#f59e0b",
    "status_warning_bg": "rgba(245, 158, 11, 0.12)",

    # Typography
    "text_primary": "#ffffff",
    "text_secondary": "#cbd5e1",
    "text_muted": "#818cf8",
    "text_subtle": "#64748b",
    "font_sans": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
    "font_mono": "'SF Mono', Monaco, 'Cascadia Code', 'Fira Code', Consolas, monospace",

    # Borders, Radius & Lighting
    "border_subtle": "rgba(255, 255, 255, 0.08)",
    "border_highlight": "rgba(99, 102, 241, 0.35)",
    "border_active": "rgba(129, 140, 248, 0.60)",
    "radius_sm": "8px",
    "radius_md": "12px",
    "radius_lg": "18px",
    "radius_pill": "999px",

    # Precision Shadows & Glows
    "shadow_card": "0 10px 30px -10px rgba(0, 0, 0, 0.6), inset 0 1px 0 rgba(255, 255, 255, 0.08)",
    "shadow_elevated": "0 20px 40px -15px rgba(0, 0, 0, 0.75), inset 0 1px 0 rgba(255, 255, 255, 0.12)",
    "glow_indigo": "0 0 25px -5px rgba(99, 102, 241, 0.30)",
    "glow_emerald": "0 0 25px -5px rgba(16, 185, 129, 0.30)",
    "glow_rose": "0 0 25px -5px rgba(244, 63, 94, 0.35)",

    # Animation
    "transition_fast": "0.18s cubic-bezier(0.16, 1, 0.3, 1)",
    "transition_smooth": "0.28s cubic-bezier(0.16, 1, 0.3, 1)",
}
