import re
import os

js_path = os.path.join("frontend", "assets", "index-BjpYy6M3.js")
with open(js_path, "r", encoding="utf-8") as f:
    code = f.read()

# Find all fetch calls
print("=== FETCH CALLS ===")
for m in re.finditer(r'fetch\(`([^`]+)`([^)]*)\)', code):
    url = m.group(1)
    opts = m.group(2)
    print(f"URL: {url} | OPTS: {opts[:50]}")

for m in re.finditer(r'fetch\(("[^"]+"|[^,)]+)([^)]*)\)', code):
    raw = m.group(1)
    if '`' not in raw:
        print(f"RAW: {raw} | OPTS: {m.group(2)[:50]}")

# Find all window.open calls
print("\n=== WINDOW.OPEN CALLS ===")
for m in re.finditer(r'window\.open\(`([^`]+)`', code):
    print(m.group(1))

# Find image src assignments
print("\n=== IMAGE SRC ASSIGNMENTS ===")
for m in re.finditer(r'src\s*=\s*`([^`]+)`', code):
    print(m.group(1))
