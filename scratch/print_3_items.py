import sys, os
sys.path.insert(0, os.path.abspath("."))
import json
with open("downloads/P24006PEDGP91507B01_inspection_report.json", "r", encoding="utf-8") as f:
    data = json.load(f)

for item in data.get("characteristics", []):
    t = item.get("cleaned_text", "")
    if "50-CHWR-4033" in t:
        print("MATCHED 50-CHWR-4033:")
        print(item)
    if "3NIT" in t:
        print("MATCHED 3NIT:")
        print(item)
    if "5036-AS1" in t:
        print("MATCHED 5036-AS1:")
        print(item)
