import requests
import time

# 1. Test status endpoint
r = requests.get('http://127.0.0.1:8008/api/process/status')
print('STATUS endpoint:', r.status_code, r.json())

# 2. Test documents endpoint (verify processed document is first)
r_docs = requests.get('http://127.0.0.1:8008/api/documents')
docs = r_docs.json().get('documents', [])
print(f'DOCUMENTS endpoint: total={len(docs)}, first={docs[0]["id"] if docs else None}, processed={docs[0]["processed"] if docs else None}')

# 3. Test process endpoint with caching (pages 1 to 9)
t0 = time.time()
r_proc = requests.post(
    'http://127.0.0.1:8008/api/process/P25008CTDPEPI1241501A01-09_P%26ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D?pages=1,2,3,4,5,6,7,8,9&use_yolo=true'
)
elapsed = time.time() - t0
print(f'PROCESS endpoint (cached): status={r_proc.status_code}, time={round(elapsed, 4)}s, characteristics={len(r_proc.json().get("characteristics", []))}')

# 4. Check status again
r_after = requests.get('http://127.0.0.1:8008/api/process/status')
print('STATUS after cached call:', r_after.status_code, r_after.json())
