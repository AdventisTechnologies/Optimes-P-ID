import os
import sys

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
main_path = os.path.join(base_dir, "main.py")

with open(main_path, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Replace Stage 1 duplicate functions with clean import from branch_binary_tailed
start_marker = "def clean_scanner_margins(img: np.ndarray) -> np.ndarray:"
end_marker = "    return b1_path, b2_path, b3_path, b4_path, gray_path, bw_path, pdf_path\n\n"

start_idx = content.find(start_marker)
end_idx = content.find(end_marker) + len(end_marker)

stage1_import = """# ==============================================================================
# STAGE 1: Universal Ingestion, Tiled Rendering & 4-Branch Extraction Engine
# Integrated from CAD 4-Branch Layer Extraction Engine (branch-binary-tailed)
# ==============================================================================
from branch_binary_tailed import (
    clean_scanner_margins,
    clean_boundary_artifacts,
    extract_branches,
    clean_binary_drawing,
    enhance_raster_drawing,
    render_pdf_page_tiled,
    process_pdf,
    export_branch_outputs,
)

"""

content = content[:start_idx] + stage1_import + content[end_idx:]

# 2. Update process_multipage_pdf signature & call
old_sig = 'def process_multipage_pdf(pdf_path: str, page_selection: str = "all", output_dir: str = "downloads", use_yolo: bool = True):'
new_sig = '''def process_multipage_pdf(
    pdf_path: str,
    page_selection: str = "all",
    output_dir: str = "downloads",
    use_yolo: bool = True,
    target_dpi: float = 300.0,
    tile_size: int = 2500,
    max_dimension: int = 12000
):'''
assert old_sig in content, "old_sig not found"
content = content.replace(old_sig, new_sig, 1)

old_call = "        gray, binary, branches = process_pdf(resolved_path, page_num=p_idx)"
new_call = """        gray, binary, branches = process_pdf(
            resolved_path,
            page_num=p_idx,
            target_dpi=target_dpi,
            tile_size=tile_size,
            max_dimension=max_dimension
        )"""
assert old_call in content, "old_call not found"
content = content.replace(old_call, new_call, 1)

# 3. Update argparse in main.py
old_args = """    parser.add_argument("--gui", action="store_true", help="Launch interactive layer preview viewer after execution")

    args = parser.parse_args()"""

new_args = """    parser.add_argument("--dpi", type=float, default=300.0, help="Target rendering DPI for vector CAD drawings (default: 300.0)")
    parser.add_argument("--tile-size", type=int, default=2500, help="Tile size in pixels for massive canvas rendering (default: 2500)")
    parser.add_argument("--max-dimension", type=int, default=12000, help="Adaptive ceiling for maximum canvas dimension (default: 12000)")
    parser.add_argument("--gui", action="store_true", help="Launch interactive layer preview viewer after execution")

    args = parser.parse_args()"""

assert old_args in content, "old_args not found"
content = content.replace(old_args, new_args, 1)

old_run = """    result_dict = process_multipage_pdf(
        pdf_path=drawing_file,
        page_selection=args.pages,
        output_dir=args.output_dir,
        use_yolo=not args.no_yolo
    )"""

new_run = """    result_dict = process_multipage_pdf(
        pdf_path=drawing_file,
        page_selection=args.pages,
        output_dir=args.output_dir,
        use_yolo=not args.no_yolo,
        target_dpi=args.dpi,
        tile_size=args.tile_size,
        max_dimension=args.max_dimension
    )"""

assert old_run in content, "old_run not found"
content = content.replace(old_run, new_run, 1)

backup_path = os.path.join(base_dir, "main.py.bak")
with open(backup_path, "w", encoding="utf-8") as f:
    with open(main_path, "r", encoding="utf-8") as orig:
        f.write(orig.read())

with open(main_path, "w", encoding="utf-8") as f:
    f.write(content)

print(f"main.py updated successfully! Backup saved to {backup_path}")
