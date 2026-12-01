import re

with open('frontend/assets/index-BjpYy6M3.js', 'r', encoding='utf-8') as f:
    code = f.read()

ids = re.findall(r'getElementById\(["\']([^"\']+)["\']\)', code)
print("Total getElementById calls:", len(ids))
unique_ids = sorted(list(set(ids)))
print("Unique IDs:", unique_ids)

