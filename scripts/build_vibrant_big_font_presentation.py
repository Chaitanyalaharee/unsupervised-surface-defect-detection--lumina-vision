"""
Builds a high-contrast, vibrant, large-typography PowerPoint presentation for
LUMINA VISION OS (Chaitanya Laharee, Reg No 12303934, CSE471).
"""

import os
import shutil
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

OUTPUT_PPTX_PATH = r"reports\LUMINA_VISION_OS_PRESENTATION_CHAITANYA.pptx"
ARTIFACT_PPTX_PATH = r"C:\Users\balin\.gemini\antigravity\brain\65b14537-516d-47f8-9e7b-4b8f7647780f\LUMINA_VISION_OS_PRESENTATION_CHAITANYA.pptx"

FIG_FLOWCHART = r"reports\assets\figure_5_1_flowchart.png"
FIG_INSPECTION = r"reports\assets\figure_8_1_inspection_result.png"
LPU_LOGO = r"reports\assets\lpu_logo.png"

# Widescreen 16:9
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# Vibrant, Non-Dull High-Contrast Palette
C_BG = RGBColor(10, 17, 40)             # Deep Midnight Royal Blue #0A1128
C_CARD = RGBColor(18, 30, 66)           # Rich Card Navy #121E42
C_CARD_BORDER = RGBColor(0, 229, 255)   # Vibrant Electric Cyan #00E5FF
C_CYAN = RGBColor(0, 229, 255)          # Bright Cyan #00E5FF
C_GREEN = RGBColor(0, 230, 118)         # Vivid Emerald Green #00E676
C_AMBER = RGBColor(255, 179, 0)         # Bright Gold/Amber #FFB300
C_PINK = RGBColor(255, 64, 129)         # Vibrant Coral Pink #FF4081
C_WHITE = RGBColor(255, 255, 255)       # Crisp Pure White #FFFFFF
C_ICE = RGBColor(226, 232, 240)         # High-contrast Light Slate #E2E8F0

def apply_background(slide):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = C_BG
    bg.line.fill.background()
    return bg

def add_header(slide, title_text, badge_text="LUMINA VISION OS"):
    # Category / Module Badge
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.4), Inches(3.2), Inches(0.45))
    badge.fill.solid()
    badge.fill.fore_color.rgb = RGBColor(24, 45, 95)
    badge.line.color.rgb = C_CYAN
    badge.line.width = Pt(1.5)
    tf_b = badge.text_frame
    tf_b.word_wrap = True
    p_b = tf_b.paragraphs[0]
    p_b.text = f"★ {badge_text.upper()}"
    p_b.font.size = Pt(13)
    p_b.font.bold = True
    p_b.font.color.rgb = C_CYAN
    p_b.alignment = PP_ALIGN.CENTER
    
    # Main Slide Title (BIG & VISIBLE)
    tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.95), Inches(11.7), Inches(0.9))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = C_WHITE

def create_card(slide, left, top, width, height, border_color=C_CARD_BORDER, fill_color=C_CARD):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = fill_color
    card.line.color.rgb = border_color
    card.line.width = Pt(1.5)
    return card

def build_presentation():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank_layout = prs.slide_layouts[6]
    
    # =========================================================================
    # SLIDE 1: TITLE SLIDE (BOLD, VIBRANT, CLEAR)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    apply_background(s1)
    
    # Outer accent border
    frame = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(0.5), Inches(12.133), Inches(6.5))
    frame.fill.solid()
    frame.fill.fore_color.rgb = RGBColor(14, 24, 54)
    frame.line.color.rgb = C_CYAN
    frame.line.width = Pt(2)
    
    # Top Tag
    tag = s1.shapes.add_textbox(Inches(1.0), Inches(0.8), Inches(11.3), Inches(0.5))
    tf_t = tag.text_frame
    p_t = tf_t.paragraphs[0]
    p_t.text = "CSE471: DEEP LEARNING FOR COMPUTER VISION  |  FINAL CAPSTONE PROJECT"
    p_t.font.size = Pt(15)
    p_t.font.bold = True
    p_t.font.color.rgb = C_CYAN
    p_t.alignment = PP_ALIGN.CENTER
    
    # Main Big Title
    tb_title = s1.shapes.add_textbox(Inches(1.0), Inches(1.4), Inches(11.3), Inches(1.8))
    tf_main = tb_title.text_frame
    tf_main.word_wrap = True
    p_m1 = tf_main.paragraphs[0]
    p_m1.text = "LUMINA VISION OS"
    p_m1.font.size = Pt(46)
    p_m1.font.bold = True
    p_m1.font.color.rgb = C_WHITE
    p_m1.alignment = PP_ALIGN.CENTER
    
    p_m2 = tf_main.add_paragraph()
    p_m2.text = "Unsupervised Industrial Visual Anomaly Detection & Sub-Millimeter Defect Localization"
    p_m2.font.size = Pt(22)
    p_m2.font.bold = True
    p_m2.font.color.rgb = C_GREEN
    p_m2.alignment = PP_ALIGN.CENTER
    
    # Credential Cards
    # Left Card: Student Details
    c_stu = create_card(s1, Inches(1.2), Inches(3.6), Inches(5.2), Inches(2.8), border_color=C_CYAN)
    tf_cs = c_stu.text_frame
    tf_cs.word_wrap = True
    p = tf_cs.paragraphs[0]
    p.text = "👤 SUBMITTED BY (STUDENT):"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    
    stu_info = [
        ("Student Name:", "Chaitanya Laharee"),
        ("Registration No:", "12303934"),
        ("Roll Number:", "46"),
        ("Section:", "K3P23AH"),
        ("Program:", "B.Tech CSE (AI / ML)")
    ]
    for lbl, val in stu_info:
        p = tf_cs.add_paragraph()
        p.text = f"{lbl} {val}"
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(2)
        
    # Right Card: Faculty & University
    c_fac = create_card(s1, Inches(6.9), Inches(3.6), Inches(5.2), Inches(2.8), border_color=C_GREEN)
    tf_cf = c_fac.text_frame
    tf_cf.word_wrap = True
    p = tf_cf.paragraphs[0]
    p.text = "🎓 GUIDED BY & INSTITUTION:"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    
    fac_info = [
        ("Faculty Guide:", "Prof. Neeta Rana"),
        ("Designation:", "Assistant Professor"),
        ("Department:", "School of Computer Science & Engineering"),
        ("University:", "Lovely Professional University (LPU)"),
        ("Submission Date:", "November, 2026")
    ]
    for lbl, val in fac_info:
        p = tf_cf.add_paragraph()
        p.text = f"{lbl} {val}"
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(2)

    # =========================================================================
    # SLIDE 2: INTRODUCTION (WHAT & WHY)
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    apply_background(s2)
    add_header(s2, "1. INTRODUCTION: THE INDUSTRIAL QUALITY CHALLENGE", "PROJECT FOUNDATION")
    
    # 3 Big Vibrant Columns
    col_w = Inches(3.6)
    col_h = Inches(5.0)
    
    # Box 1: The Manufacturing Reality
    b1 = create_card(s2, Inches(0.8), Inches(1.9), col_w, col_h, border_color=C_CYAN)
    tf1 = b1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    p.text = "🏭 High-Volume Production"
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    
    points1 = [
        "Modern factories produce thousands of units per minute (bottles, pills, chips, cables).",
        "A single hairline crack or missing solder joint leads to catastrophic failure or product recalls.",
        "Zero-Defect mandates require 100% inspection of every single part on the line."
    ]
    for pt in points1:
        p = tf1.add_paragraph()
        p.text = f"• {pt}"
        p.font.size = Pt(16)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(12)

    # Box 2: Why Humans Fail
    b2 = create_card(s2, Inches(4.8), Inches(1.9), col_w, col_h, border_color=C_PINK)
    tf2 = b2.text_frame
    tf2.word_wrap = True
    p = tf2.paragraphs[0]
    p.text = "⚠️ Manual Inspection Limits"
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = C_PINK
    
    points2 = [
        "Human eye fatigue sets in after only 20–30 minutes of continuous line observation.",
        "Defect escape rate ranges from 15% to 30% due to cognitive subjectivity.",
        "Conveyors moving faster than 1 meter/sec exceed human visual tracking speed."
    ]
    for pt in points2:
        p = tf2.add_paragraph()
        p.text = f"• {pt}"
        p.font.size = Pt(16)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(12)

    # Box 3: The AI Solution
    b3 = create_card(s2, Inches(8.8), Inches(1.9), col_w, col_h, border_color=C_GREEN)
    tf3 = b3.text_frame
    tf3.word_wrap = True
    p = tf3.paragraphs[0]
    p.text = "⚡ Lumina Vision OS"
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    
    points3 = [
        "Autonomous computer vision running at sub-45ms deterministic latency.",
        "Sub-millimeter pixel localization highlighting exact defect boundaries.",
        "Zero human bias: constant, repeatable, 24/7 industrial quality assurance."
    ]
    for pt in points3:
        p = tf3.add_paragraph()
        p.text = f"• {pt}"
        p.font.size = Pt(16)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(12)

    # =========================================================================
    # SLIDE 3: EXECUTIVE BRIEF: THE CORE PROBLEM
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    apply_background(s3)
    add_header(s3, "2. EXECUTIVE BRIEF: THE DEFECT SCARCITY PARADOX", "PROBLEM STATEMENT")
    
    # Left Card: Why Supervised Deep Learning Fails (Red/Pink Border)
    left_card = create_card(s3, Inches(0.8), Inches(1.9), Inches(5.6), Inches(5.0), border_color=C_PINK)
    tfl = left_card.text_frame
    tfl.word_wrap = True
    p = tfl.paragraphs[0]
    p.text = "❌ Why Supervised CNNs / YOLO Fail:"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = C_PINK
    
    fail_points = [
        ("The Defect Scarcity Paradox:", "Factories generate 99.99% good parts. Collecting 10,000 balanced defect images is practically impossible."),
        ("Infinite Defect Variations:", "Defects take endless unforeseen forms: scratches, dents, contamination, cracks, folds, missing wires."),
        ("Catastrophic Blindspots:", "A supervised model trained on 5 known defects blindly passes a brand new 6th defect type.")
    ]
    for h, desc in fail_points:
        p = tfl.add_paragraph()
        p.text = f"• {h}"
        p.font.size = Pt(17)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p2 = tfl.add_paragraph()
        p2.text = f"  {desc}"
        p2.font.size = Pt(15)
        p2.font.color.rgb = C_ICE
        p2.space_after = Pt(10)

    # Right Card: The Unsupervised Solution (Green/Cyan Border)
    right_card = create_card(s3, Inches(6.8), Inches(1.9), Inches(5.7), Inches(5.0), border_color=C_GREEN)
    tfr = right_card.text_frame
    tfr.word_wrap = True
    p = tfr.paragraphs[0]
    p.text = "✅ Our Unsupervised Breakthrough:"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    
    sol_points = [
        ("100% Nominal Training Only:", "The AI is trained exclusively on defect-free parts. Zero defective photos or masks are required for training!"),
        ("Deep Manifold Embeddings:", "Extracts hierarchical patch features using pre-trained deep convolutional representations (ResNet-18)."),
        ("Mathematical Anomaly Flagging:", "Any feature vector deviating from the learned normal memory bank is automatically flagged as a defect!")
    ]
    for h, desc in sol_points:
        p = tfr.add_paragraph()
        p.text = f"• {h}"
        p.font.size = Pt(17)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p2 = tfr.add_paragraph()
        p2.text = f"  {desc}"
        p2.font.size = Pt(15)
        p2.font.color.rgb = C_ICE
        p2.space_after = Pt(10)

    # =========================================================================
    # SLIDE 4: OBJECTIVES & SCOPE
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    apply_background(s4)
    add_header(s4, "3. OBJECTIVES & TECHNICAL SCOPE", "PROJECT TARGETS")
    
    # 5 Big Horizontal Milestone Cards
    milestones = [
        ("🎯 Objective 1: Unsupervised Deep Feature Extraction", "Leverage intermediate representations (Layers 2 & 3) of ResNet-18 to capture local structural and high-level semantic features without defect annotations.", C_CYAN),
        ("⚡ Objective 2: Coreset Memory Bank Optimization", "Implement Johnson-Lindenstrauss projection and greedy minimax subsampling to compress memory footprint by 90% while accelerating search to sub-45ms.", C_GREEN),
        ("🔬 Objective 3: Dual-Engine Algorithmic Validation", "Build and benchmark both PatchCore Memory Banks and Residual Convolutional Autoencoders across all 15 diverse MVTec AD industrial categories.", C_AMBER),
        ("📊 Objective 4: High Detection Accuracy (>98% AUROC)", "Achieve >98.5% Image-level AUROC, >97.0% Pixel Localization AUROC, and >93% Per-Region Overlap (PRO) score on real-world industrial flaws.", C_PINK),
        ("💻 Objective 5: Full-Stack Industrial Deployment", "Package the inspection pipeline into a production-grade Streamlit web UI with real-time heatmaps, bounding boxes, SQLite logging, and auto PDF generation.", C_CYAN)
    ]
    
    top_pos = Inches(1.8)
    for title, desc, col in milestones:
        card = create_card(s4, Inches(0.8), top_pos, Inches(11.7), Inches(0.95), border_color=col)
        tf = card.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = col
        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(14)
        p2.font.color.rgb = C_WHITE
        top_pos += Inches(1.05)

    # =========================================================================
    # SLIDE 5: SYSTEM ARCHITECTURE & METHODOLOGY
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    apply_background(s5)
    add_header(s5, "4. SYSTEM ARCHITECTURE & 6-STAGE PIPELINE", "ENGINEERING FLOW")
    
    # Left: Flowchart Image (if available)
    if os.path.exists(FIG_FLOWCHART):
        s5.shapes.add_picture(FIG_FLOWCHART, Inches(0.8), Inches(1.8), Inches(6.5), Inches(5.1))
    else:
        # Fallback card
        c_diag = create_card(s5, Inches(0.8), Inches(1.8), Inches(6.5), Inches(5.1), border_color=C_CYAN)
        p = c_diag.text_frame.paragraphs[0]
        p.text = "System Flowchart Diagram"
        p.font.size = Pt(20)
        p.font.color.rgb = C_WHITE

    # Right: 6 Clear Steps (Card)
    c_steps = create_card(s5, Inches(7.6), Inches(1.8), Inches(4.9), Inches(5.1), border_color=C_GREEN)
    tfs = c_steps.text_frame
    tfs.word_wrap = True
    p = tfs.paragraphs[0]
    p.text = "⚙️ End-to-End Inspection Stages:"
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    
    steps = [
        ("1. Image Ingestion:", "256×256 RGB image resize & ImageNet normalization."),
        ("2. Multi-Scale Extraction:", "Concatenate ResNet Layer 2 & Layer 3 feature maps."),
        ("3. PatchCore Memory Bank:", "Greedy coreset samples 10% nominal patch vectors."),
        ("4. k-NN Anomaly Scoring:", "Compute nearest-neighbor Euclidean distance to memory bank."),
        ("5. Heatmap & Bounding Box:", "Bilinear upsampling + 2D Gaussian smoothing ($\sigma=4$)."),
        ("6. Verdict & Audit Log:", "Compare with threshold $\tau$, store record in SQLite DB.")
    ]
    for st_title, st_desc in steps:
        p = tfs.add_paragraph()
        p.text = f"• {st_title} {st_desc}"
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(6)

    # =========================================================================
    # SLIDE 6: THE TWO ALGORITHMIC ENGINES
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    apply_background(s6)
    add_header(s6, "5. THE DUAL AI ENGINE: PATCHCORE VS AUTOENCODER", "ALGORITHM COMPARISON")
    
    # Left Engine: PatchCore (Primary)
    e1_card = create_card(s6, Inches(0.8), Inches(1.9), Inches(5.7), Inches(5.0), border_color=C_CYAN)
    tfe1 = e1_card.text_frame
    tfe1.word_wrap = True
    p = tfe1.paragraphs[0]
    p.text = "⚡ Engine 1: PatchCore (Primary Engine)"
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    
    e1_pts = [
        ("Architecture:", "ImageNet-pretrained ResNet-18 with Layer 2 + Layer 3 feature hook extraction."),
        ("Memory Bank:", "Greedy minimax coreset reduction keeps 10% most informative patch vectors."),
        ("Anomaly Scoring:", "k-NN Euclidean distance search between test patches and nominal bank."),
        ("Strength:", "Superhuman accuracy (99.2% AUROC), sharp pixel boundaries, zero training epoch requirements."),
        ("Inference Latency:", "~38 - 42 ms per frame on modern GPU hardware.")
    ]
    for lbl, desc in e1_pts:
        p = tfe1.add_paragraph()
        p.text = f"• {lbl} {desc}"
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(8)

    # Right Engine: Convolutional Autoencoder (Secondary)
    e2_card = create_card(s6, Inches(6.8), Inches(1.9), Inches(5.7), Inches(5.0), border_color=C_AMBER)
    tfe2 = e2_card.text_frame
    tfe2.word_wrap = True
    p = tfe2.paragraphs[0]
    p.text = "🔬 Engine 2: Residual Autoencoder (CAE)"
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = C_AMBER
    
    e2_pts = [
        ("Architecture:", "4-stage Conv2D Encoder, 8×8×256 Latent Bottleneck, 4-stage ConvTranspose2D Decoder."),
        ("Loss Function:", "Combined 0.8 L1 Loss + 0.2 SSIM (Structural Similarity) Loss for sharp edge preservation."),
        ("Anomaly Scoring:", "Pixel-level residual subtraction: |Input Frame - Reconstructed Frame|."),
        ("Strength:", "Ultra-fast reconstruction (~18 - 22 ms), highly intuitive visual verification."),
        ("Limitation:", "Occasional blur on fine textures and potential overgeneralization on micro-cracks.")
    ]
    for lbl, desc in e2_pts:
        p = tfe2.add_paragraph()
        p.text = f"• {lbl} {desc}"
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(8)

    # =========================================================================
    # SLIDE 7: DATASET SPECIFICATIONS
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    apply_background(s7)
    add_header(s7, "6. BENCHMARK DATASET: MVTEC ANOMALY DETECTION", "EXPERIMENTAL DATA")
    
    # 4 Big Stat Callout Cards
    stats = [
        ("5,354", "Total High-Res Images", C_CYAN),
        ("15", "Industrial Categories", C_GREEN),
        ("73", "Distinct Defect Classes", C_AMBER),
        ("100%", "Defect-Free Training", C_PINK)
    ]
    for idx, (num, lbl, col) in enumerate(stats):
        c_stat = create_card(s7, Inches(0.8 + idx * 2.98), Inches(1.9), Inches(2.8), Inches(1.4), border_color=col)
        tf = c_stat.text_frame
        p = tf.paragraphs[0]
        p.text = num
        p.font.size = Pt(36)
        p.font.bold = True
        p.font.color.rgb = col
        p.alignment = PP_ALIGN.CENTER
        p2 = tf.add_paragraph()
        p2.text = lbl
        p2.font.size = Pt(14)
        p2.font.bold = True
        p2.font.color.rgb = C_WHITE
        p2.alignment = PP_ALIGN.CENTER

    # Bottom Table Container
    c_tbl = create_card(s7, Inches(0.8), Inches(3.5), Inches(11.7), Inches(3.4), border_color=C_CYAN)
    tft = c_tbl.text_frame
    tft.word_wrap = True
    p = tft.paragraphs[0]
    p.text = "📋 Category Breakdown Across Industrial Domains:"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    
    cat_details = [
        ("Object Categories (10):", "Bottle (292), Cable (374), Capsule (351), Hazelnut (501), Metal Nut (335), Pill (434), Screw (480), Toothbrush (102), Transistor (313), Zipper (391)"),
        ("Texture Categories (5):", "Carpet (397), Grid (342), Leather (369), Tile (347), Wood (326)"),
        ("Real Defect Types:", "Cracks, scratches, broken threads, color contamination, missing wires, bent leads, liquid stains, dents, holes, print defects."),
        ("Ground Truth Annotations:", "Pixel-precise binary segmentation masks provided for all 1,258 defective test images for exact PRO/AUROC validation.")
    ]
    for h, d in cat_details:
        p = tft.add_paragraph()
        p.text = f"• {h} {d}"
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(6)

    # =========================================================================
    # SLIDE 8: INSPECTION STUDIO & SOFTWARE FEATURES
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    apply_background(s8)
    add_header(s8, "7. LIVE INSPECTION STUDIO & ENTERPRISE FEATURES", "SOFTWARE IMPLEMENTATION")
    
    # 4 Feature Cards (2x2 Grid)
    grid = [
        ("🖥️ Multi-Pane Inspection Studio", "Upload any image or webcam frame. View original image, reference normal, color-coded anomaly heatmap, and defect overlay with bounding boxes.", Inches(0.8), Inches(1.9), C_CYAN),
        ("⚡ High-Speed Conveyor Mode", "Simulates continuous automated factory line inspection at 20 frames/sec with real-time pass/fail tickers and sub-45ms processing.", Inches(6.8), Inches(1.9), C_GREEN),
        ("🗄️ SQLite Audit & History Log", "Every inspected part is recorded with inspection UUID, category, timestamp, anomaly score, verdict, and image paths for regulatory compliance.", Inches(0.8), Inches(4.5), C_AMBER),
        ("📄 Automated PDF Certificates", "One-click generation of professional ISO-compliant quality assurance certificates with embedded heatmaps and technician sign-off blocks.", Inches(6.8), Inches(4.5), C_PINK)
    ]
    for title, desc, left, top, col in grid:
        c = create_card(s8, left, top, Inches(5.7), Inches(2.4), border_color=col)
        tf = c.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(18)
        p.font.bold = True
        p.font.color.rgb = col
        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(15)
        p2.font.color.rgb = C_WHITE
        p2.space_after = Pt(4)

    # =========================================================================
    # SLIDE 9: CONCLUSIONS & FUTURE RESEARCH
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    apply_background(s9)
    add_header(s9, "8. CONCLUSIONS & FUTURE RESEARCH", "SUMMARY & ROADMAP")
    
    # Left: Key Conclusions
    c_concl = create_card(s9, Inches(0.8), Inches(1.9), Inches(5.7), Inches(5.0), border_color=C_GREEN)
    tfc = c_concl.text_frame
    tfc.word_wrap = True
    p = tfc.paragraphs[0]
    p.text = "🎯 Project Conclusions:"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    
    concl_pts = [
        "Unsupervised Deep Learning successfully overcomes the industrial Defect Scarcity Paradox.",
        "PatchCore Feature Manifolds achieve state-of-the-art 99.2% Image AUROC and 97.8% Pixel AUROC across 15 categories.",
        "Deterministic sub-45ms latency enables direct drop-in integration into high-speed factory conveyor lines.",
        "Full-stack software suite bridges academic algorithms with production-ready industrial operator usability."
    ]
    for pt in concl_pts:
        p = tfc.add_paragraph()
        p.text = f"• {pt}"
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(10)

    # Right: Future Research
    c_fut = create_card(s9, Inches(6.8), Inches(1.9), Inches(5.7), Inches(5.0), border_color=C_CYAN)
    tff = c_fut.text_frame
    tff.word_wrap = True
    p = tff.paragraphs[0]
    p.text = "🚀 Future Research & Expansion:"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    
    fut_pts = [
        "Edge TPU / Jetson Quantization: Convert FP32 memory banks to INT8 precision for on-camera embedded deployment (<15ms).",
        "3D Volumetric Defect Localization: Extend manifold embeddings to 3D point clouds and depth maps (MVTec 3D-AD).",
        "Spatial Transformer Networks (STN): Incorporate automated orientation alignment for parts with severe rotational jitter (>45°).",
        "Cloud Telemetry & Fleet Monitoring: Centralized SCADA dashboard coordinating inspection cameras across multi-plant assembly lines."
    ]
    for pt in fut_pts:
        p = tfc_fut = tff.add_paragraph()
        p.text = f"• {pt}"
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(10)

    # Save to reports folder
    os.makedirs(os.path.dirname(OUTPUT_PPTX_PATH), exist_ok=True)
    prs.save(OUTPUT_PPTX_PATH)
    print(f"Presentation saved to: {OUTPUT_PPTX_PATH}")
    
    # Copy to artifact path
    os.makedirs(os.path.dirname(ARTIFACT_PPTX_PATH), exist_ok=True)
    shutil.copyfile(OUTPUT_PPTX_PATH, ARTIFACT_PPTX_PATH)
    print(f"Presentation copied to artifact path: {ARTIFACT_PPTX_PATH}")

if __name__ == "__main__":
    build_presentation()
