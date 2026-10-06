import requests

# Test document endpoint
r = requests.get('http://127.0.0.1:8008/api/document/P25008CTDPEPI1241501A01-09_P%26ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D?page=1')
data = r.json()
print("Document P1:", r.status_code)
print("Total characteristics:", len(data.get("characteristics", [])))
print("Total pages:", data.get("total_pages"))
print("Processed pages:", data.get("processed_pages"))
print("Layers available:", list(data.get("layer_urls", {}).keys()))

# Test thumbnail endpoint
r_thumb = requests.get('http://127.0.0.1:8008/api/thumbnail/P25008CTDPEPI1241501A01-09_P%26ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D/1')
print("Thumbnail P1:", r_thumb.status_code, "Length:", len(r_thumb.content))

# Test frontend static index
r_fe = requests.get('http://127.0.0.1:8008/')
print("Frontend index:", r_fe.status_code)
