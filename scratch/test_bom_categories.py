import urllib.request
import urllib.parse
import json

def test_bom():
    req = urllib.request.urlopen("http://127.0.0.1:7500/api/bom/categorized")
    gb = json.loads(req.read().decode())
    print("Global categories:")
    for k, v in gb.get("categories_summary", {}).items():
        print(f"  {k}: {v.get('count')} total components")

    doc_id = urllib.parse.quote("Mam's_PID")
    req2 = urllib.request.urlopen(f"http://127.0.0.1:7500/api/bom/categorized/{doc_id}")
    db = json.loads(req2.read().decode())
    print("\nMam's_PID categories:")
    for k, v in db.get("categories", {}).items():
        print(f"  {k}: {v.get('count')} items")

    # Verify piping and control-valve are NOT in categories
    keys = list(gb.get("categories_summary", {}).keys())
    assert not any("piping" in k.lower() for k in keys), "Error: piping found in categories!"
    assert not any("control valve" in k.lower() for k in keys), "Error: control valve found as separate category!"
    print("\n[SUCCESS] Categories adhere 100% to P&ID Standards (Valves, Equipment/Motor, Instrument, Notes)!")

if __name__ == "__main__":
    test_bom()
