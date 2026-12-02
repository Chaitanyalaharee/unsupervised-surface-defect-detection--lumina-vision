"""
Builds a crisp, PURE WHITE background PowerPoint presentation with
BIG dark text and EASY, everyday beginner-friendly vocabulary.

Project ID: 23
Title: Unsupervised Industrial Surface-Defect Detector
"""

import os
import shutil
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

OUTPUT_PPTX_PATH = r"reports\LUMINA_VISION_OS_PRESENTATION_CHAITANYA.pptx"
ARTIFACT_PPTX_PATH = r"C:\Users\balin\.gemini\antigravity\brain\65b14537-516d-47f8-9e7b-4b8f7647780f\LUMINA_VISION_OS_PRESENTATION_CHAITANYA.pptx"

FIG_ROC = r"artifacts\experiment_results\bottle\roc_comparison.png"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# Crisp White + Vibrant High-Contrast Academic Palette
C_WHITE = RGBColor(255, 255, 255)
C_INK = RGBColor(15, 23, 42)           # Very Dark Navy-Black #0F172A
C_TEXT = RGBColor(30, 41, 59)          # Dark Slate #1E293B
C_MUTED = RGBColor(71, 85, 105)        # Medium Slate #475569

C_BLUE = RGBColor(29, 78, 216)         # Royal Blue #1D4ED8
C_BLUE_BG = RGBColor(239, 246, 255)    # Soft Sky Tint #EFF6FF

C_GREEN = RGBColor(4, 120, 87)         # Deep Emerald #047857
C_GREEN_BG = RGBColor(236, 253, 245)   # Soft Mint Tint #ECFDF5

C_RED = RGBColor(190, 18, 60)          # Crisp Crimson #BE123C
C_RED_BG = RGBColor(255, 241, 242)     # Soft Rose Tint #FFF1F2

C_AMBER = RGBColor(180, 83, 9)         # Rich Amber #B45309
C_AMBER_BG = RGBColor(255, 251, 235)   # Soft Cream Tint #FFFBEB

C_PURPLE = RGBColor(109, 40, 217)      # Rich Violet #6D28D9
C_PURPLE_BG = RGBColor(245, 243, 255)  # Soft Lavender Tint #F5F3FF

C_GRAY_BG = RGBColor(248, 250, 252)    # Clean Off-White #F8FAFC
C_BORDER = RGBColor(203, 213, 225)     # Crisp Card Border #CBD5E1


def set_white_bg(slide):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = C_WHITE
    bg.line.fill.background()
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(0.14))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_BLUE
    bar.line.fill.background()


def add_slide_header(slide, title: str, tag: str, slide_num: int):
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(0.32), Inches(3.6), Inches(0.38))
    pill.fill.solid()
    pill.fill.fore_color.rgb = C_BLUE_BG
    pill.line.color.rgb = C_BLUE
    pill.line.width = Pt(1.5)
    tf_p = pill.text_frame
    tf_p.margin_left = tf_p.margin_right = tf_p.margin_top = tf_p.margin_bottom = Inches(0.02)
    p = tf_p.paragraphs[0]
    p.text = f"PROJECT ID: 23  |  {tag.upper()}"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = C_BLUE
    p.alignment = PP_ALIGN.CENTER

    sn = slide.shapes.add_textbox(Inches(11.5), Inches(0.32), Inches(1.2), Inches(0.38))
    p_sn = sn.text_frame.paragraphs[0]
    p_sn.text = f"{slide_num} / 9"
    p_sn.font.size = Pt(14)
    p_sn.font.bold = True
    p_sn.font.color.rgb = C_MUTED
    p_sn.alignment = PP_ALIGN.RIGHT

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.78), Inches(12.0), Inches(0.72))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_bottom = 0
    p_t = tf.paragraphs[0]
    p_t.text = title
    p_t.font.size = Pt(32)
    p_t.font.bold = True
    p_t.font.color.rgb = C_INK

    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.52), Inches(12.03), Inches(0.03))
    div.fill.solid()
    div.fill.fore_color.rgb = C_BORDER
    div.line.fill.background()


def make_card(slide, left, top, width, height, fill_rgb=C_GRAY_BG, border_rgb=C_BLUE, border_pt=2.0):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = fill_rgb
    card.line.color.rgb = border_rgb
    card.line.width = Pt(border_pt)
    tf = card.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.22)
    tf.margin_right = Inches(0.22)
    tf.margin_top = Inches(0.18)
    tf.margin_bottom = Inches(0.15)
    return card, tf


def add_bullet(tf, heading: str, body: str = "", h_size=18, b_size=17, h_color=C_INK, space_after=12):
    p = tf.add_paragraph() if tf.paragraphs[0].text else tf.paragraphs[0]
    p.space_after = Pt(space_after)
    r1 = p.add_run()
    r1.text = heading
    r1.font.size = Pt(h_size)
    r1.font.bold = True
    r1.font.color.rgb = h_color
    if body:
        r2 = p.add_run()
        r2.text = f" {body}"
        r2.font.size = Pt(b_size)
        r2.font.bold = False
        r2.font.color.rgb = C_TEXT


def build_deck():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: TITLE SLIDE (PROJECT ID 23 + EASY COURSE BRIEF + CREDENTIALS)
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_white_bg(s1)

    id_box = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(0.45), Inches(4.5), Inches(0.5))
    id_box.fill.solid()
    id_box.fill.fore_color.rgb = C_BLUE
    id_box.line.fill.background()
    p_id = id_box.text_frame.paragraphs[0]
    p_id.text = "PROJECT ID: 23  |  COURSE PROJECT (CSE471)"
    p_id.font.size = Pt(15)
    p_id.font.bold = True
    p_id.font.color.rgb = C_WHITE
    p_id.alignment = PP_ALIGN.CENTER

    tb_t = s1.shapes.add_textbox(Inches(0.75), Inches(1.1), Inches(11.8), Inches(1.35))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    p1 = tf_t.paragraphs[0]
    p1.text = "Unsupervised Industrial Surface-Defect Detector"
    p1.font.size = Pt(40)
    p1.font.bold = True
    p1.font.color.rgb = C_INK
    p2 = tf_t.add_paragraph()
    p2.text = "LUMINA VISION OS — Finding Product Defects Using Only Normal Training Photos"
    p2.font.size = Pt(20)
    p2.font.bold = True
    p2.font.color.rgb = C_BLUE

    _, tf_brief = make_card(s1, Inches(0.75), Inches(2.55), Inches(11.83), Inches(2.35), fill_rgb=C_BLUE_BG, border_rgb=C_BLUE, border_pt=2.0)
    p_bh = tf_brief.paragraphs[0]
    p_bh.text = "PROJECT GOAL IN SIMPLE WORDS"
    p_bh.font.size = Pt(15)
    p_bh.font.bold = True
    p_bh.font.color.rgb = C_BLUE
    p_bh.space_after = Pt(6)

    p_b1 = tf_brief.add_paragraph()
    p_b1.text = (
        "Train an Autoencoder and a PatchCore AI model using ONLY good (defect-free) product photos—"
        "because real factories have very few damaged samples. Then test how well the AI spots "
        "damaged items on a separate test set."
    )
    p_b1.font.size = Pt(18)
    p_b1.font.bold = True
    p_b1.font.color.rgb = C_INK
    p_b1.space_after = Pt(10)

    p_b2 = tf_brief.add_paragraph()
    r_d1 = p_b2.add_run()
    r_d1.text = "Output: "
    r_d1.font.size = Pt(16)
    r_d1.font.bold = True
    r_d1.font.color.rgb = C_GREEN
    r_d2 = p_b2.add_run()
    r_d2.text = "Defect Detector + ROC/AUC Test Report   |   "
    r_d2.font.size = Pt(16)
    r_d2.font.bold = True
    r_d2.font.color.rgb = C_INK
    r_d3 = p_b2.add_run()
    r_d3.text = "Dataset: MVTec Anomaly Detection (MVTec AD)"
    r_d3.font.size = Pt(16)
    r_d3.font.bold = True
    r_d3.font.color.rgb = C_PURPLE

    _, tf_stu = make_card(s1, Inches(0.75), Inches(5.15), Inches(5.75), Inches(1.85), fill_rgb=C_GRAY_BG, border_rgb=C_BORDER, border_pt=1.5)
    p_sh = tf_stu.paragraphs[0]
    p_sh.text = "SUBMITTED BY"
    p_sh.font.size = Pt(14)
    p_sh.font.bold = True
    p_sh.font.color.rgb = C_BLUE
    p_sh.space_after = Pt(4)
    for line in [
        "Name: Chaitanya Laharee  |  Roll No: 46",
        "Reg. No: 12303934  |  Section: K3P23AH",
        "Program: B.Tech CSE (AI / ML)",
    ]:
        p = tf_stu.add_paragraph()
        p.text = line
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = C_INK
        p.space_after = Pt(2)

    _, tf_fac = make_card(s1, Inches(6.83), Inches(5.15), Inches(5.75), Inches(1.85), fill_rgb=C_GRAY_BG, border_rgb=C_BORDER, border_pt=1.5)
    p_fh = tf_fac.paragraphs[0]
    p_fh.text = "GUIDED BY & INSTITUTION"
    p_fh.font.size = Pt(14)
    p_fh.font.bold = True
    p_fh.font.color.rgb = C_GREEN
    p_fh.space_after = Pt(4)
    for line in [
        "Faculty Guide: Prof. Neeta Rana",
        "Course: CSE471 – Deep Learning for Computer Vision",
        "Lovely Professional University (LPU), Punjab",
    ]:
        p = tf_fac.add_paragraph()
        p.text = line
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = C_INK
        p.space_after = Pt(2)

    # =========================================================================
    # SLIDE 2: INTRODUCTION (SIMPLE TERMS)
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    set_white_bg(s2)
    add_slide_header(s2, "1. Introduction: Why Do We Need This?", "Introduction", 2)

    cards_s2 = [
        ("🏭 The Factory Problem", C_BLUE_BG, C_BLUE, [
            ("Checking Every Item:", "Factories make bottles, pills, cables, and metal parts every second. Even one crack or scratch is bad."),
            ("Human Checking is Hard:", "Workers get tired eyes after 20–30 minutes and can miss tiny damage on fast conveyor belts."),
        ]),
        ("❌ Why Normal AI Struggles", C_RED_BG, C_RED, [
            ("Too Few Bad Photos:", "Factories mostly make good items, so collecting thousands of broken photos for training is nearly impossible."),
            ("Surprise Defects:", "Normal AI only finds damage types it already saw before. It misses brand-new kinds of damage."),
        ]),
        ("✅ Our Smart Idea", C_GREEN_BG, C_GREEN, [
            ("Learn Only From Good:", "We teach the AI only what a healthy product looks like—no broken training photos needed."),
            ("Spot & Highlight Flaws:", "If a new photo looks different from normal, the AI says DEFECT and colors the damaged spot red."),
        ]),
    ]

    for idx, (hdr, bg_c, bd_c, pts) in enumerate(cards_s2):
        left = Inches(0.65 + idx * 4.1)
        _, tf = make_card(s2, left, Inches(1.8), Inches(3.85), Inches(5.15), fill_rgb=bg_c, border_rgb=bd_c)
        p0 = tf.paragraphs[0]
        p0.text = hdr
        p0.font.size = Pt(22)
        p0.font.bold = True
        p0.font.color.rgb = bd_c
        p0.space_after = Pt(16)
        for h, b in pts:
            add_bullet(tf, f"• {h}", b, h_size=18, b_size=17, h_color=C_INK, space_after=16)

    # =========================================================================
    # SLIDE 3: OBJECTIVES (SIMPLE CLEAR GOALS)
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    set_white_bg(s3)
    add_slide_header(s3, "2. Project Objectives (Our Main Goals)", "Objectives", 3)

    objs = [
        ("1. Train Only on Good Photos", "Teach AI models using only healthy images, with strict checks so test images never leak into training.", C_BLUE, C_BLUE_BG),
        ("2. Build Two AI Models", "Build and compare a Convolutional Autoencoder and a PatchCore (ResNet-18) detector.", C_PURPLE, C_PURPLE_BG),
        ("3. Automatic Pass/Fail Cutoff", "Pick the Pass/Fail cutoff limit using only healthy check images (never peeking at test answers).", C_GREEN, C_GREEN_BG),
        ("4. Measure Accuracy (ROC/AUC)", "Test how clearly the AI separates good vs. broken parts across all 15 MVTec product types.", C_AMBER, C_AMBER_BG),
        ("5. Easy-to-Use Web App", "Create a website where users upload a photo, see red defect heatmaps + boxes, and save PDF reports.", C_RED, C_RED_BG),
    ]
    for i, (t, d, col, bg) in enumerate(objs):
        top = Inches(1.78 + i * 1.07)
        _, tf = make_card(s3, Inches(0.65), top, Inches(12.03), Inches(0.92), fill_rgb=bg, border_rgb=col, border_pt=1.8)
        p = tf.paragraphs[0]
        r1 = p.add_run()
        r1.text = f"{t}:  "
        r1.font.size = Pt(20)
        r1.font.bold = True
        r1.font.color.rgb = col
        r2 = p.add_run()
        r2.text = d
        r2.font.size = Pt(18)
        r2.font.bold = False
        r2.font.color.rgb = C_INK

    # =========================================================================
    # SLIDE 4: DATASET (SIMPLE TERMS)
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    set_white_bg(s4)
    add_slide_header(s4, "3. Dataset: MVTec Anomaly Detection (MVTec AD)", "Dataset", 4)

    stats = [
        ("5,354", "Total Factory Photos", C_BLUE, C_BLUE_BG),
        ("15", "Product Types", C_GREEN, C_GREEN_BG),
        ("73", "Kinds of Damage", C_PURPLE, C_PURPLE_BG),
        ("0", "Broken Photos in Training", C_RED, C_RED_BG),
    ]
    for i, (val, lbl, col, bg) in enumerate(stats):
        left = Inches(0.65 + i * 3.07)
        _, tf = make_card(s4, left, Inches(1.8), Inches(2.85), Inches(1.55), fill_rgb=bg, border_rgb=col)
        p = tf.paragraphs[0]
        p.text = val
        p.font.size = Pt(40)
        p.font.bold = True
        p.font.color.rgb = col
        p.alignment = PP_ALIGN.CENTER
        p2 = tf.add_paragraph()
        p2.text = lbl
        p2.font.size = Pt(16)
        p2.font.bold = True
        p2.font.color.rgb = C_INK
        p2.alignment = PP_ALIGN.CENTER

    _, tf_ds = make_card(s4, Inches(0.65), Inches(3.6), Inches(12.03), Inches(3.4), fill_rgb=C_GRAY_BG, border_rgb=C_BORDER)
    ds_bullets = [
        ("• 10 Solid Objects:", "Bottle, Cable, Capsule, Hazelnut, Metal Nut, Pill, Screw, Toothbrush, Transistor, Zipper."),
        ("• 5 Surface Textures:", "Carpet, Grid, Leather, Tile, Wood."),
        ("• Train vs. Test Split:", "3,629 healthy photos are split into 85% Training + 15% Validation check. 1,725 separate Test photos (467 good + 1,258 damaged) have human damage masks."),
        ("• Image Preparation:", "Every photo is checked for errors, converted to RGB color, resized to equal size, and gently rotated/flipped safely during Autoencoder training."),
    ]
    for h, b in ds_bullets:
        add_bullet(tf_ds, h, b, h_size=19, b_size=18, h_color=C_BLUE, space_after=11)

    # =========================================================================
    # SLIDE 5: SYSTEM ARCHITECTURE (CLEAN FLOWCHART, NO NUMBERS, EASY WORDS)
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    set_white_bg(s5)
    add_slide_header(s5, "4. How the System Works (Step-by-Step)", "Architecture", 5)

    make_card(s5, Inches(0.65), Inches(1.8), Inches(7.35), Inches(5.15), fill_rgb=C_WHITE, border_rgb=C_BORDER)

    def add_flow_node(slide, left, top, width, height, title_str, sub_str, bg_rgb, bd_rgb, text_rgb=C_INK):
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        box.fill.solid()
        box.fill.fore_color.rgb = bg_rgb
        box.line.color.rgb = bd_rgb
        box.line.width = Pt(2.0)
        tf_n = box.text_frame
        tf_n.word_wrap = True
        tf_n.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf_n.margin_left = tf_n.margin_right = Inches(0.08)
        tf_n.margin_top = tf_n.margin_bottom = Inches(0.04)
        p_a = tf_n.paragraphs[0]
        p_a.text = title_str
        p_a.font.size = Pt(14)
        p_a.font.bold = True
        p_a.font.color.rgb = text_rgb
        p_a.alignment = PP_ALIGN.CENTER
        if sub_str:
            p_b = tf_n.add_paragraph()
            p_b.text = sub_str
            p_b.font.size = Pt(11.5)
            p_b.font.bold = False
            p_b.font.color.rgb = C_TEXT
            p_b.alignment = PP_ALIGN.CENTER

    def add_arrow_label(slide, left, top, width, height, symbol):
        tb = slide.shapes.add_textbox(left, top, width, height)
        tf_ar = tb.text_frame
        tf_ar.margin_left = tf_ar.margin_right = tf_ar.margin_top = tf_ar.margin_bottom = 0
        p_ar = tf_ar.paragraphs[0]
        p_ar.text = symbol
        p_ar.font.size = Pt(20)
        p_ar.font.bold = True
        p_ar.font.color.rgb = C_BLUE
        p_ar.alignment = PP_ALIGN.CENTER

    # Row 1
    add_flow_node(s5, Inches(0.90), Inches(2.15), Inches(2.05), Inches(1.15), "Input Photo", "(Upload or Dataset)", C_BLUE_BG, C_BLUE, C_BLUE)
    add_arrow_label(s5, Inches(2.95), Inches(2.50), Inches(0.35), Inches(0.45), "→")
    add_flow_node(s5, Inches(3.30), Inches(2.15), Inches(2.05), Inches(1.15), "File Safety Check", "(Make sure valid image)", C_GRAY_BG, C_MUTED, C_INK)
    add_arrow_label(s5, Inches(5.35), Inches(2.50), Inches(0.35), Inches(0.45), "→")
    add_flow_node(s5, Inches(5.70), Inches(2.15), Inches(2.05), Inches(1.15), "Image Clean-Up", "(RGB, Resize, Scale)", C_GRAY_BG, C_MUTED, C_INK)

    add_arrow_label(s5, Inches(6.50), Inches(3.35), Inches(0.45), Inches(0.38), "↓")
    add_arrow_label(s5, Inches(4.10), Inches(3.35), Inches(0.45), Inches(0.38), "↓")
    add_arrow_label(s5, Inches(1.70), Inches(3.35), Inches(0.45), Inches(0.38), "↓")

    # Row 2
    add_flow_node(s5, Inches(0.90), Inches(3.78), Inches(2.05), Inches(1.15), "Object Check", "(Right product type?)", C_AMBER_BG, C_AMBER, C_AMBER)
    add_flow_node(s5, Inches(3.30), Inches(3.78), Inches(2.05), Inches(1.15), "PatchCore AI", "(Compare to memory)", C_PURPLE_BG, C_PURPLE, C_PURPLE)
    add_flow_node(s5, Inches(5.70), Inches(3.78), Inches(2.05), Inches(1.15), "Autoencoder AI", "(Redraw & check error)", C_PURPLE_BG, C_PURPLE, C_PURPLE)

    add_arrow_label(s5, Inches(4.10), Inches(4.98), Inches(0.45), Inches(0.38), "↓")
    add_arrow_label(s5, Inches(6.50), Inches(4.98), Inches(0.45), Inches(0.38), "↓")

    # Row 3
    add_flow_node(s5, Inches(2.10), Inches(5.40), Inches(2.45), Inches(1.15), "Pass / Fail Decision", "(Compare to limit)", C_GREEN_BG, C_GREEN, C_GREEN)
    add_arrow_label(s5, Inches(4.60), Inches(5.75), Inches(0.35), Inches(0.45), "→")
    add_flow_node(s5, Inches(5.00), Inches(5.40), Inches(2.75), Inches(1.15), "Result & Report", "(Heatmap, Box, DB, PDF)", C_RED_BG, C_RED, C_RED)

    _, tf_pipe = make_card(s5, Inches(8.25), Inches(1.8), Inches(4.43), Inches(5.15), fill_rgb=C_BLUE_BG, border_rgb=C_BLUE)
    p0 = tf_pipe.paragraphs[0]
    p0.text = "What Happens Inside"
    p0.font.size = Pt(22)
    p0.font.bold = True
    p0.font.color.rgb = C_BLUE
    p0.space_after = Pt(14)

    steps = [
        ("• Check the Photo:", "Reject broken or wrong files before running AI."),
        ("• Prepare the Image:", "Convert to standard RGB color and equal size."),
        ("• Score for Flaws:", "PatchCore or Autoencoder measures how strange the image looks."),
        ("• Show Where It Is:", "Draws a red heat map and cyan box around the damage."),
        ("• Save & Export:", "Records the scan in SQLite database and creates a PDF."),
    ]
    for h, b in steps:
        add_bullet(tf_pipe, h, b, h_size=17, b_size=16, h_color=C_INK, space_after=12)

    # =========================================================================
    # SLIDE 6: ALGORITHMS IN EASY WORDS (PATCHCORE VS AUTOENCODER)
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    set_white_bg(s6)
    add_slide_header(s6, "5. The Two AI Models Explained Simply", "AI Models", 6)

    _, tf_pc = make_card(s6, Inches(0.65), Inches(1.8), Inches(5.85), Inches(5.15), fill_rgb=C_GREEN_BG, border_rgb=C_GREEN)
    p = tf_pc.paragraphs[0]
    p.text = "Model A: PatchCore (Our Best Model)"
    p.font.size = Pt(21)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    p.space_after = Pt(12)
    for h, b in [
        ("• Pre-trained Eyes (ResNet-18):", "Uses a ready-made vision network (middle layers: layer2 + layer3) to read edges and shapes."),
        ("• Normal Memory Album:", "Saves a smart, compact album (coreset) of normal image pieces."),
        ("• Spot the Difference:", "Compares each piece of a new photo to the closest normal piece. Big difference = Defect!"),
        ("• Why It Wins:", "Catches tiny cracks and scratches cleanly without blurring."),
    ]:
        add_bullet(tf_pc, h, b, h_size=17, b_size=16, h_color=C_INK, space_after=12)

    _, tf_ae = make_card(s6, Inches(6.83), Inches(1.8), Inches(5.85), Inches(5.15), fill_rgb=C_PURPLE_BG, border_rgb=C_PURPLE)
    p = tf_ae.paragraphs[0]
    p.text = "Model B: Convolutional Autoencoder"
    p.font.size = Pt(21)
    p.font.bold = True
    p.font.color.rgb = C_PURPLE
    p.space_after = Pt(12)
    for h, b in [
        ("• Shrink & Rebuild:", "An Encoder shrinks the photo to a tiny summary; a Decoder rebuilds it back to full size."),
        ("• Learned Only Normal:", "Trained on healthy images using MSE + L1 error loss so it only knows how to draw good items."),
        ("• Spot the Error:", "Subtracts the redrawn image from the real photo—damaged areas stand out as error."),
        ("• Weakness:", "Sometimes blurs textures or accidentally redraws small defects."),
    ]:
        add_bullet(tf_ae, h, b, h_size=17, b_size=16, h_color=C_INK, space_after=12)

    # =========================================================================
    # SLIDE 7: ROC / AUC EVALUATION & TEST RESULTS (SIMPLE WORDS)
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    set_white_bg(s7)
    add_slide_header(s7, "6. Test Results: How Well Did the AI Perform?", "ROC / AUC Results", 7)

    make_card(s7, Inches(0.65), Inches(1.8), Inches(5.6), Inches(5.15), fill_rgb=C_WHITE, border_rgb=C_BORDER)
    if os.path.exists(FIG_ROC):
        s7.shapes.add_picture(FIG_ROC, Inches(0.8), Inches(2.0), width=Inches(5.3))

    _, tf_res = make_card(s7, Inches(6.5), Inches(1.8), Inches(6.18), Inches(5.15), fill_rgb=C_GRAY_BG, border_rgb=C_BLUE)
    p = tf_res.paragraphs[0]
    p.text = "Tested on All 15 Categories (1,725 Test Photos)"
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = C_BLUE
    p.space_after = Pt(12)

    for h, b, col in [
        ("• What ROC-AUC Means:", "Measures how cleanly the AI separates good vs. broken photos (100% = perfect, 50% = guessing).", C_INK),
        ("• PatchCore Average Score:", "94.22% Image ROC-AUC  |  96.89% Pixel Location AUC  |  82.03% F1.", C_GREEN),
        ("• Best Categories:", "Bottle: 100%  |  Hazelnut: 100%  |  Tile: 99.93%  |  Leather: 99.90%  |  Cable: 99.61%.", C_INK),
        ("• Autoencoder Average Score:", "64.05% Image ROC-AUC  |  70.18% Pixel AUC (Bottle: 83.49%) — PatchCore is much stronger.", C_PURPLE),
    ]:
        add_bullet(tf_res, h, b, h_size=17, b_size=16, h_color=col, space_after=14)

    # =========================================================================
    # SLIDE 8: WEBSITE & DEMO FEATURES (SIMPLE WORDS)
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    set_white_bg(s8)
    add_slide_header(s8, "7. Live Web Application (Built with Streamlit)", "Live System", 8)

    feats = [
        ("🔬 Inspection Studio", "Upload your own photo or pick a sample from 15 categories (plus custom objects) to get instant PASS / DEFECT results.", C_BLUE, C_BLUE_BG),
        ("🌡️ Clear Heatmaps & Boxes", "Shows side-by-side photos, glowing red heatmaps over flaws, cyan boxes around damage, and warns if wrong item uploaded.", C_GREEN, C_GREEN_BG),
        ("🎬 Live Demo & Charts", "Includes 4 guided AI demos plus interactive ROC charts, confusion matrices, and Autoencoder training loss graphs.", C_PURPLE, C_PURPLE_BG),
        ("🗄️ History & PDF Reports", "Every check is saved in an SQLite database so operators can search past scans or download a clean PDF report.", C_AMBER, C_AMBER_BG),
    ]
    positions = [
        (Inches(0.65), Inches(1.8)),
        (Inches(6.83), Inches(1.8)),
        (Inches(0.65), Inches(4.5)),
        (Inches(6.83), Inches(4.5)),
    ]
    for (title, desc, col, bg), (l, t) in zip(feats, positions):
        _, tf = make_card(s8, l, t, Inches(5.85), Inches(2.45), fill_rgb=bg, border_rgb=col)
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(21)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(8)
        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(17)
        p2.font.color.rgb = C_INK

    # =========================================================================
    # SLIDE 9: CONCLUSIONS & FUTURE IMPROVEMENTS (SIMPLE WORDS)
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    set_white_bg(s9)
    add_slide_header(s9, "8. Conclusions & Future Improvements", "Conclusion", 9)

    _, tf_c = make_card(s9, Inches(0.65), Inches(1.8), Inches(5.85), Inches(5.15), fill_rgb=C_GREEN_BG, border_rgb=C_GREEN)
    p = tf_c.paragraphs[0]
    p.text = "✅ What We Achieved"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    p.space_after = Pt(14)
    for h, b in [
        ("• No Defect Labels Needed:", "Successfully trained models using only healthy images across all 15 factory product types."),
        ("• PatchCore Outperformed AE:", "PatchCore beat the Autoencoder by +30.2% in average Image ROC-AUC (94.22% vs 64.05%)."),
        ("• Complete Working App:", "Built a real inspection web app with heatmaps, boxes, SQLite history, and PDF export."),
    ]:
        add_bullet(tf_c, h, b, h_size=18, b_size=17, h_color=C_INK, space_after=14)

    _, tf_f = make_card(s9, Inches(6.83), Inches(1.8), Inches(5.85), Inches(5.15), fill_rgb=C_BLUE_BG, border_rgb=C_BLUE)
    p = tf_f.paragraphs[0]
    p.text = "🚀 Future Improvements"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = C_BLUE
    p.space_after = Pt(14)
    for h, b in [
        ("• Faster Speed with GPU:", "Use an NVIDIA GPU and FAISS search to inspect items much faster than CPU."),
        ("• Handle Rotated Parts Better:", "Auto-straighten rotated items like Screws and improve thresholds for tiny flaws."),
        ("• Live Factory Camera:", "Connect a real webcam/factory camera feed and add REST API support."),
    ]:
        add_bullet(tf_f, h, b, h_size=18, b_size=17, h_color=C_INK, space_after=14)

    os.makedirs(os.path.dirname(OUTPUT_PPTX_PATH), exist_ok=True)
    prs.save(OUTPUT_PPTX_PATH)
    print(f"Saved easy-word white PPTX to: {OUTPUT_PPTX_PATH}")
    os.makedirs(os.path.dirname(ARTIFACT_PPTX_PATH), exist_ok=True)
    shutil.copyfile(OUTPUT_PPTX_PATH, ARTIFACT_PPTX_PATH)
    print(f"Copied to artifact path: {ARTIFACT_PPTX_PATH}")


if __name__ == "__main__":
    build_deck()
