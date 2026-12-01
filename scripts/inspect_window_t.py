import asyncio
import json
import requests
import websockets
import subprocess
import time

CDP_PORT = 9299
try:
    r = requests.get(f'http://127.0.0.1:{CDP_PORT}/json', timeout=2)
    pages = r.json()
    ws_url = pages[0]['webSocketDebuggerUrl']
except Exception:
    cmd = [r'C:\Program Files\Google\Chrome\Application\chrome.exe', '--headless=new', '--disable-gpu', '--no-sandbox', f'--remote-debugging-port={CDP_PORT}', 'about:blank']
    subprocess.Popen(cmd)
    time.sleep(2)
    r = requests.get(f'http://127.0.0.1:{CDP_PORT}/json', timeout=2)
    ws_url = r.json()[0]['webSocketDebuggerUrl']

async def inspect():
    ws = await websockets.connect(ws_url)
    req_id = 0
    async def call(method, params=None):
        nonlocal req_id
        req_id += 1
        msg = {'id': req_id, 'method': method, 'params': params or {}}
        await ws.send(json.dumps(msg))
        while True:
            resp = json.loads(await ws.recv())
            if resp.get('id') == req_id:
                return resp

    await call('Page.enable')
    await call('Runtime.enable')
    await call('Page.navigate', {'url': 'http://127.0.0.1:7500/'})
    await asyncio.sleep(2)
    await call('Runtime.evaluate', {
        'expression': 'localStorage.setItem("optimes_auth_user", JSON.stringify({username: "Vishal. R", role: "originator"})); location.reload();'
    })
    await asyncio.sleep(3)

    res = await call('Runtime.evaluate', {
        'expression': '''(() => {
            const t = window.t || {};
            const chars = (t.reportData && t.reportData.characteristics) || [];
            const assocs = (t.associationData && t.associationData.associations) || [];
            return {
                docId: t.currentDocId,
                docName: t.currentDocName,
                page: t.currentPage,
                totalPages: t.totalPages,
                charsCount: chars.length,
                assocsCount: assocs.length,
                sampleChar: chars.slice(0, 2),
                sampleAssoc: assocs.slice(0, 2)
            };
        })()''',
        'returnByValue': True
    })
    print(json.dumps(res.get('result', {}).get('result', {}).get('value'), indent=2))
    await ws.close()

if __name__ == '__main__':
    asyncio.run(inspect())
