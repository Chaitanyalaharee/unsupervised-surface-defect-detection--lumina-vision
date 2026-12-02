# UI DESIGN SYSTEM — INDUSTRIAL AI VISION 2.0

**Source of Truth:** `app/styles/tokens.py`, `app/styles/theme.py`, `app/components/ui_helpers.py`

---

## 1. Design Direction & Philosophy
- **Theme:** Modern dark industrial AI SaaS interface (midnight navy canvas, deep charcoal surfaces, soft glassmorphism, restrained rounded corners).
- **Accessibility:** High-contrast `#f1f5f9` / `#cbd5e1` text on `#060b16` / `#0d1526` surfaces, plus `@media (prefers-reduced-motion: reduce)` disabling all animations and transitions when requested by the OS.
- **Responsiveness:** Mobile/tablet breakpoint (`@media (max-width: 768px)`) scales hero typography, KPI card values, and wraps the 7-step progress bar cleanly.

---

## 2. Design Tokens (`DESIGN_TOKENS`)

| Category | Token | Value | Usage |
|---|---|---|---|
| **Background** | `bg_canvas` | `#060b16` | Primary application canvas |
| **Background** | `bg_canvas_alt` | `#0b1324` | Radial ambient gradient stop |
| **Background** | `bg_sidebar` | `#080e1c` | Navigation sidebar background |
| **Surface** | `surface_card` | `rgba(15, 23, 42, 0.78)` | Glassmorphic KPI & content panels |
| **Surface** | `surface_elevated` | `rgba(22, 33, 58, 0.88)` | Elevated containers |
| **Accent** | `accent_primary` | `#3b82f6` | Electric blue primary actions |
| **Accent** | `accent_cyan` | `#22d3ee` | Highlights, breadcrumbs, active borders |
| **Accent** | `accent_violet` | `#8b5cf6` | Subtle secondary hero accent |
| **Semantic** | `status_normal` | `#22c55e` | `NORMAL — PASS` badge & normal charts |
| **Semantic** | `status_defect` | `#ef4444` | `POTENTIAL DEFECT — REVIEW` badge |
| **Semantic** | `status_warning` | `#f59e0b` | Missing artifacts / validation curves |
| **Text** | `text_primary` | `#f1f5f9` | Headings, KPI values |
| **Text** | `text_secondary` | `#cbd5e1` | Body copy & subtitles |
| **Text** | `text_muted` | `#94a3b8` | Captions, labels, group headers |
| **Radius** | `radius_sm / md / lg / pill` | `8px / 12px / 16px / 999px` | Buttons, cards, hero, badges |
| **Transition** | `transition_fast` | `0.2s cubic-bezier(0.4, 0, 0.2, 1)` | Card elevation & hover feedback |

---

## 3. Information Architecture (5 Groups · 9 Views)
- **OVERVIEW:** `Dashboard`
- **INSPECTION:** `Live Inspection` (7-step guided workstation), `Anomaly Visualization`, `Live Demo Centre` (Demos A–D)
- **INTELLIGENCE:** `AI Models` (Explorer & Comparison), `Performance Analytics`
- **DATA MANAGEMENT:** `Dataset Explorer`, `Inspection History`
- **SYSTEM:** `About and Documentation`

---

## 4. Reusable Components (`app/components/ui_helpers.py`)
- `render_breadcrumbs(group, page, detail=None)`
- `render_page_banner(title, subtitle, group=None)`
- `render_kpi_card(label, value, subtext="")`
- `render_status_badge(status)`
- `render_step_progress(steps, current_step)`
- `render_empty_state(title, message)`
- `navigate_to(page_name)`
