import urllib.request
import urllib.parse
import json

base_url = 'http://127.0.0.1:7500'
doc_id = "Mam's_PID"
enc = urllib.parse.quote(doc_id)

print("=== 1. Test Instrumentation JSON (All Sheets) ===")
with urllib.request.urlopen(f"{base_url}/api/export/{enc}/instrumentation/json") as res:
    data = json.loads(res.read().decode('utf-8'))
    doc = data['documents'][0]
    print('Status:', res.status)
    print('Document ID:', doc['document_id'])
    print('Sheets count:', len(doc['sheets']))
    for s in doc['sheets']:
        print(f"  {s['sheet_name']}: {s['total_objects']} objects")
    print('Has sheet 1 key:', 'sheet 1' in doc, 'Has sheet 2 key:', 'sheet 2' in doc)

print("\n=== 2. Test Instrumentation CSV (All Sheets) ===")
with urllib.request.urlopen(f"{base_url}/api/export/{enc}/instrumentation/csv") as res:
    csv_txt = res.read().decode('utf-8')
    lines = [l for l in csv_txt.splitlines() if l.strip()]
    print('Status:', res.status)
    print('CSV rows:', len(lines))
    print('Header:', lines[0])
    sheets = set(l.split(',')[2] for l in lines[1:])
    print('Sheets present in CSV:', sheets)

print("\n=== 3. Test BOM JSON (All Sheets) ===")
with urllib.request.urlopen(f"{base_url}/api/export/{enc}/bom/json") as res:
    data = json.loads(res.read().decode('utf-8'))
    print('Status:', res.status)
    print('Total components:', data['total_components'])
    doc = data['documents'][0]
    print('Sheets count:', len(doc['sheets']))
    for s in doc['sheets']:
        print(f"  {s['sheet_name']}: {s['total_components']} components")
    print('Has sheet 1 key:', 'sheet 1' in doc, 'Has sheet 2 key:', 'sheet 2' in doc)

print("\n=== 4. Test BOM CSV (All Sheets) ===")
with urllib.request.urlopen(f"{base_url}/api/export/{enc}/bom/csv") as res:
    csv_txt = res.read().decode('utf-8')
    lines = [l for l in csv_txt.splitlines() if l.strip()]
    print('Status:', res.status)
    print('CSV rows:', len(lines))
    print('Header:', lines[0])
    sheets = set(l.split(',')[1] for l in lines[1:])
    print('Sheets present in CSV:', sheets)

print("\n=== 5. Test DB Export Hierarchical with doc_id ===")
with urllib.request.urlopen(f"{base_url}/api/db/export/hierarchical?doc_id={enc}") as res:
    data = json.loads(res.read().decode('utf-8'))
    doc = data['documents'][0]
    print('Status:', res.status)
    print('Document ID:', doc['document_id'])
    print('Sheets count:', len(doc['sheets']))

print("\n=== 6. Test Master Project Exports ===")
with urllib.request.urlopen(f"{base_url}/api/export/all/json") as res:
    data = json.loads(res.read().decode('utf-8'))
    print('Master JSON docs count:', len(data['documents']))
    print('Master JSON BOM components:', data['total_components'])

print("\nALL API TESTS PASSED!")
