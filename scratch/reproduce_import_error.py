import json
import os
import sys
import time
import subprocess
import urllib.request
import websocket
import base64

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
if not os.path.exists(CHROME_PATH):
    CHROME_PATH = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

proc = subprocess.Popen([
    CHROME_PATH,
    "--remote-debugging-port=9222",
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "http://127.0.0.1:7500"
])
time.sleep(2)

try:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json").read())
    page_tab = next(t for t in tabs if t.get("type") == "page")
    ws_url = page_tab["webSocketDebuggerUrl"]
    ws = websocket.create_connection(ws_url, timeout=15)

    msg_id = 0
    def send(method, params=None):
        global msg_id
        msg_id += 1
        ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
        while True:
            res = json.loads(ws.recv())
            if res.get("id") == msg_id:
                return res.get("result", {})
            if "method" in res:
                if res["method"] == "Runtime.consoleAPICalled":
                    args = res.get("params", {}).get("args", [])
                    print("[Console]", [a.get("value") for a in args])
                elif res["method"] == "Network.requestWillBeSent":
                    req = res.get("params", {}).get("request", {})
                    print(f"[Network Req] {req.get('method')} {req.get('url')}")
                elif res["method"] == "Network.responseReceived":
                    resp = res.get("params", {}).get("response", {})
                    print(f"[Network Resp] {resp.get('status')} {resp.get('url')}")
                elif res["method"] == "Network.loadingFailed":
                    print(f"[Network FAIL] {res.get('params')}")

    def eval_js(expr):
        res = send("Runtime.evaluate", {"expression": expr, "returnByValue": True})
        return res.get("result", {}).get("value")

    send("Page.enable")
    send("Network.enable")
    send("Runtime.enable")
    send("DOM.enable")

    send("Page.navigate", {"url": "http://127.0.0.1:7500"})
    time.sleep(2)

    # Log in as Originator
    print("Logging in as Originator...")
    eval_js("""
    (() => {
        const u = document.getElementById('login-username');
        const p = document.getElementById('login-password');
        const b = document.getElementById('login-submit-btn');
        if (u) u.value = 'Originator';
        if (p) p.value = '123';
        if (b) b.click();
    })()
    """)
    time.sleep(1)

    # Find node #orig-file-pid
    doc = send("DOM.getDocument")
    pid_input = send("DOM.querySelector", {
        "nodeId": doc["root"]["nodeId"],
        "selector": "#orig-file-pid"
    })

    test2_pdf = os.path.abspath(r"Optimes-P-ID\samples\Test2.pdf")
    print(f"Setting file {test2_pdf} on #orig-file-pid...")
    send("DOM.setFileInputFiles", {
        "nodeId": pid_input["nodeId"],
        "files": [test2_pdf]
    })

    eval_js("""
    (() => {
        const inp = document.getElementById('orig-file-pid');
        if (inp) {
            inp.dispatchEvent(new Event('change', { bubbles: true }));
        }
    })()
    """)
    time.sleep(2)

    print("Now clicking Finish button (#import-finish-btn)...")
    eval_js("document.getElementById('import-finish-btn')?.click()")

    time.sleep(5)

    status_text = eval_js("document.getElementById('orig-pipeline-status')?.textContent")
    print(f"STATUS AFTER FINISH: '{status_text}'")

    shot = send("Page.captureScreenshot")
    out_dir = os.path.abspath(r"Optimes-P-ID\scratch")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "after_finish.png"), "wb") as f:
        f.write(base64.b64decode(shot["data"]))
    print("Saved after_finish.png")

    ws.close()
finally:
    proc.terminate()
