import csv
import numpy as np

files = [
    ("P24006PEDGP91501B01", "samples/P24006PEDGP91501B01_Fused_and_Missing_BOM.csv"),
    ("Bioxcent", "samples/Bioxcent_Fused_and_Missing_BOM.csv"),
    ("Mam's_PID", "samples/Mam's_PID_Fused_and_Missing_BOM.csv")
]

for doc_id, path in files:
    with open(path, "r", encoding="utf-8") as f:
        reader = list(csv.reader(f))
    header = reader[0]
    
    yolo_conf_idx = -1
    for i, h in enumerate(header):
        if "confidence yolo" in h.lower():
            yolo_conf_idx = i
            break
            
    all_confs = []
    mapped_confs = []
    unmapped_confs = []
    
    for r in reader[1:]:
        val_str = r[yolo_conf_idx].strip().replace("%", "") if yolo_conf_idx < len(r) else ""
        try:
            val = float(val_str)
            all_confs.append(val)
            tag = r[5].strip()
            if "unmapped" in tag.lower():
                unmapped_confs.append(val)
            else:
                mapped_confs.append(val)
        except ValueError:
            pass
            
    print(f"\n==========================================")
    print(f"Document: {doc_id} (Total rows: {len(reader)-1})")
    print(f"==========================================")
    if all_confs:
        arr = np.array(all_confs)
        print(f"Overall Average YOLO: {np.mean(arr):.2f}%")
        print(f"Median YOLO:          {np.median(arr):.2f}%")
        print(f"Min YOLO:             {np.min(arr):.2f}%")
        print(f"Max YOLO:             {np.max(arr):.2f}%")
        print(f"Std Dev:              {np.std(arr):.2f}%")
        
        # Percentiles
        print(f"25th percentile:      {np.percentile(arr, 25):.2f}%")
        print(f"50th percentile:      {np.percentile(arr, 50):.2f}%")
        print(f"75th percentile:      {np.percentile(arr, 75):.2f}%")
        
        # Distribution counts
        print("Distribution breakdown:")
        print(f"  < 30%:  {np.sum(arr < 30)} ({np.mean(arr < 30)*100:.1f}%)")
        print(f"  30-50%: {np.sum((arr >= 30) & (arr < 50))} ({np.mean((arr >= 30) & (arr < 50))*100:.1f}%)")
        print(f"  50-70%: {np.sum((arr >= 50) & (arr < 70))} ({np.mean((arr >= 50) & (arr < 70))*100:.1f}%)")
        print(f"  70-80%: {np.sum((arr >= 70) & (arr < 80))} ({np.mean((arr >= 70) & (arr < 80))*100:.1f}%)")
        print(f"  >= 80%: {np.sum(arr >= 80)} ({np.mean(arr >= 80)*100:.1f}%)")
        print(f"  >= 85%: {np.sum(arr >= 85)} ({np.mean(arr >= 85)*100:.1f}%)")

    if mapped_confs:
        m_arr = np.array(mapped_confs)
        print(f"\nMapped (Fused) Items ({len(mapped_confs)}):")
        print(f"  Average: {np.mean(m_arr):.2f}% | Median: {np.median(m_arr):.2f}% | Min: {np.min(m_arr):.2f}% | Max: {np.max(m_arr):.2f}%")
        
    if unmapped_confs:
        u_arr = np.array(unmapped_confs)
        print(f"\nUnmapped Items ({len(unmapped_confs)}):")
        print(f"  Average: {np.mean(u_arr):.2f}% | Median: {np.median(u_arr):.2f}% | Min: {np.min(u_arr):.2f}% | Max: {np.max(u_arr):.2f}%")
