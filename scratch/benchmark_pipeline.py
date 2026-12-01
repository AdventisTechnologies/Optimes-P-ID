import os
import sys
import time

repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

# Register PyTorch CUDA & cuDNN DLL directory early so ONNXRuntime can load CUDAExecutionProvider on RTX 5080
try:
    import torch
    torch_lib = os.path.join(os.path.dirname(torch.__file__), "lib")
    if os.path.exists(torch_lib):
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(torch_lib)
            except Exception:
                pass
        os.environ["PATH"] = torch_lib + os.pathsep + os.environ.get("PATH", "")
except Exception:
    pass

import json
from main import process_multipage_pdf

def run_benchmark():
    pdf_path = os.path.join("samples", "Mam's_PID.pdf")
    if not os.path.exists(pdf_path):
        print(f"Error: {pdf_path} does not exist!")
        return

    print("=" * 80)
    print("OPTIMUS P&ID HIGH-THROUGHPUT PIPELINE BENCHMARK")
    print("Target Hardware: NVIDIA GeForce RTX 5080 & Intel Core i9-14900K")
    print(f"Document: {pdf_path} (Pages 1-2)")
    print("=" * 80)

    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
        vram_start = torch.cuda.memory_allocated() / (1024**2)
        print(f"[Hardware] GPU: {torch.cuda.get_device_name(0)}")
        print(f"[Hardware] Initial VRAM: {vram_start:.1f} MB")
    
    t0 = time.time()
    result_path = process_multipage_pdf(
        pdf_path=pdf_path,
        page_selection="1-2",
        output_dir="downloads",
        use_yolo=True,
        target_dpi=300.0,
        tile_size=2500,
        max_dimension=12000
    )
    total_time = time.time() - t0

    print("\n" + "=" * 80)
    print("BENCHMARK RESULTS SUMMARY")
    print("=" * 80)
    print(f"[Time] Total Multi-Page Pipeline Runtime: {total_time:.2f} seconds")
    print(f"[Time] Average Throughput per Sheet: {total_time / 2:.2f} seconds/sheet")
    
    if torch.cuda.is_available():
        peak_vram = torch.cuda.max_memory_allocated() / (1024**2)
        print(f"[Hardware] Peak GPU VRAM: {peak_vram:.1f} MB")

    # Verify JSON Output
    rep_path = os.path.join("downloads", "Mam's_PID_inspection_report.json")
    if os.path.exists(rep_path):
        with open(rep_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        chars = data.get("characteristics", [])
        print(f"[Output] Total Inspection Characteristics: {len(chars)}")
        from collections import Counter
        cat_counts = Counter([c.get("characteristic_type") for c in chars])
        print(f"[Output] Breakdown by Category: {dict(cat_counts)}")
    else:
        print(f"[Warning] Inspection report {rep_path} not found!")

    print("=" * 80)

if __name__ == "__main__":
    run_benchmark()
