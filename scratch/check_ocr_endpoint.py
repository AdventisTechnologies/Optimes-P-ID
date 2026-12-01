import requests

url = 'http://127.0.0.1:7500/api/layer/P25008CTDPEPI1241501A01-09_P%26ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D/ocr_annotated?page=1'
r = requests.get(url)
print("OCR layer status:", r.status_code, "bytes:", len(r.content))
