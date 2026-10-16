import urllib.request
import json
import os

boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
file_path = 'samples/PID_Analyzer_System_Analysis.pdf'
with open(file_path, 'rb') as f:
    content = f.read()

body = (
    f'--{boundary}\r\n'
    f'Content-Disposition: form-data; name="file"; filename="{os.path.basename(file_path)}"\r\n'
    f'Content-Type: application/pdf\r\n\r\n'
).encode('utf-8') + content + f'\r\n--{boundary}--\r\n'.encode('utf-8')

req = urllib.request.Request('http://127.0.0.1:8008/api/import/inspect', data=body, method='POST')
req.add_header('Content-Type', f'multipart/form-data; boundary={boundary}')

with urllib.request.urlopen(req) as resp:
    res = json.loads(resp.read().decode())
    print('POST inspect result:', res.get('status'), res.get('filename'), 'total_pages:', res.get('total_pages'))
