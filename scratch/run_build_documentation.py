"""
OptiMES P&ID Engineering Analysis & Digitization Platform
Master Documentation Runner
Generates OptiMES_PID_Process_Flow_Documentation.docx
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# Ensure scratch directory is on sys.path
SCRATCH_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRATCH_DIR not in sys.path:
    sys.path.insert(0, SCRATCH_DIR)

from build_complete_pid_doc import OUTPUT_DOCX_PATH, RGB_MUTED, RGB_NAVY
import generate_doc_content as gdc

def build_full_documentation():
    print("[INFO] Initializing Microsoft Word Document...")
    doc = docx.Document()

    # Configure Margins
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
        # Configure Header
        header = section.header
        header_p = header.paragraphs[0]
        header_p.text = "OptiMES P&ID Engineering Analysis & Digitization Platform · Process Flow Guide"
        header_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        for r in header_p.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(8.5)
            r.font.color.rgb = RGB_MUTED

        # Configure Footer
        footer = section.footer
        footer_p = footer.paragraphs[0]
        footer_p.text = "Confidential & Proprietary · Process Engineering Operations · Production Release v2.2.0"
        footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in footer_p.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(8.5)
            r.font.color.rgb = RGB_MUTED

    print("[INFO] Building Cover Page & Metadata...")
    gdc.build_cover_page(doc)

    print("[INFO] Building Section 1: Executive Summary & Purpose...")
    gdc.build_section_1_executive_summary(doc)

    print("[INFO] Building Section 2: End-to-End System Architecture...")
    gdc.build_section_2_system_architecture(doc)

    print("[INFO] Building Section 3: Stage 1 Ingestion & Setup...")
    gdc.build_section_3_stage_1_ingestion(doc)

    print("[INFO] Building Section 4: Stage 2 4-Branch Layer Decomposition...")
    gdc.build_section_4_stage_2_four_branch_cv(doc)

    print("[INFO] Building Section 5: Stage 3 Dual AI OCR & YOLO...")
    gdc.build_section_5_stage_3_ai_ocr_yolo(doc)

    print("[INFO] Building Section 6: Stage 4 Spatial Deduplication & Parsing...")
    gdc.build_section_6_stage_4_dedup_parsing(doc)

    print("[INFO] Building Section 7: Stage 5 Hungarian Bipartite Association...")
    gdc.build_section_7_stage_5_hungarian_association(doc)

    print("[INFO] Building Section 8: Stage 6 Auto-Ballooning Engine...")
    gdc.build_section_8_stage_6_autoballooning(doc)

    print("[INFO] Building Section 9: Stage 7 Relational Database Hierarchy...")
    gdc.build_section_9_stage_7_database_hierarchy(doc)

    print("[INFO] Building Section 10: Stage 8 Web Application UI Workbench...")
    gdc.build_section_10_stage_8_web_workbench(doc)

    print("[INFO] Building Section 11: Stage 9 Comprehensive Multi-Sheet Export Architecture...")
    gdc.build_section_11_stage_9_export_architecture(doc)

    print("[INFO] Building Section 12: Layman Walkthrough (Story of a Drawing)...")
    gdc.build_section_12_layman_walkthrough(doc)

    print("[INFO] Building Section 13: Complete REST API Reference...")
    gdc.build_section_13_api_reference(doc)

    print("[INFO] Building Section 14: Quality Assurance & Performance Benchmarks...")
    gdc.build_section_14_qa_metrics_troubleshooting(doc)

    print(f"[INFO] Saving Microsoft Word Document to: {OUTPUT_DOCX_PATH}...")
    doc.save(OUTPUT_DOCX_PATH)
    
    file_size_bytes = os.path.getsize(OUTPUT_DOCX_PATH)
    file_size_kb = file_size_bytes / 1024.0
    print(f"[SUCCESS] Document created successfully! Size: {file_size_kb:.2f} KB ({file_size_bytes} bytes)")
    return OUTPUT_DOCX_PATH

if __name__ == "__main__":
    build_full_documentation()
