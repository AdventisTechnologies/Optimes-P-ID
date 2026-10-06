with open("frontend/legacy_backup/app.js", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if "orphan" in l.lower() or "renderqa" in l.lower():
        print(f"{i+1}: {l.strip()[:100]}")
