with open('frontend/assets/index-BjpYy6M3.js', 'r', encoding='utf-8') as f:
    text = f.read()

terms = ['svgOcrGroup', 'ocrBox', 'ocr-bounding-box', 'CATEGORY_COLORS', 'gold-spotlight', 'bom-table-row']
for term in terms:
    print(f"\n==================== TERM: {term} ====================")
    idx = text.find(term)
    count = 0
    while idx != -1 and count < 3:
        count += 1
        start = max(0, idx - 150)
        end = min(len(text), idx + 250)
        print(f"[{idx}]: {text[start:end]}\n")
        idx = text.find(term, idx + 1)
