import glob, pymupdf

for f in sorted(glob.glob("*.pdf")):
    try:
        doc = pymupdf.open(f)
        for i, page in enumerate(doc):
            txt = page.get_text()
            if "180019" in txt or "PDV" in txt or "180014" in txt or "180018" in txt:
                print(f"File {f} Page {i+1} has vector text matches!")
    except Exception as e:
        pass
