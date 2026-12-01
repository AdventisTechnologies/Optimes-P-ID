import json
import os
import time
import subprocess
import urllib.request
import websocket

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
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
    ws = websocket.create_connection(page_tab["webSocketDebuggerUrl"], timeout=15)
    msg_id = 0
    def send(method, params=None):
        global msg_id
        msg_id += 1
        ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
        while True:
            res = json.loads(ws.recv())
            if res.get("id") == msg_id:
                return res.get("result", {})
            if res.get("method") == "Network.loadingFailed":
                print("[Network FAIL]", res.get("params", {}).get("errorText"))
            elif res.get("method") == "Network.requestWillBeSent":
                req = res.get("params", {}).get("request", {})
                print(f"[Network Req] {req.get('method')} {req.get('url')}")
            elif res.get("method") == "Runtime.consoleAPICalled":
                args = res.get("params", {}).get("args", [])
                for a in args:
                    v = str(a.get("value"))
                    if "error" in v.lower() or "fail" in v.lower():
                        print("[Console Error]", v)

    def eval_js(expr):
        return send("Runtime.evaluate", {"expression": expr, "returnByValue": True}).get("result", {}).get("value")

    send("Page.enable")
    send("Network.enable")
    send("Runtime.enable")
    send("DOM.enable")
    send("Page.navigate", {"url": "http://127.0.0.1:7500"})
    time.sleep(2)

    eval_js("""
        document.getElementById('login-username').value='Originator';
        document.getElementById('login-password').value='123';
        document.getElementById('login-submit-btn').click();
    """)
    time.sleep(1)

    doc = send("DOM.getDocument")
    pid_input = send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#orig-file-pid"})
    desktop_pdf = r"C:\Users\Admin\Desktop\Test2.pdf"
    print(f"Uploading file from: {desktop_pdf}")
    send("DOM.setFileInputFiles", {"nodeId": pid_input["nodeId"], "files": [desktop_pdf]})
    eval_js("document.getElementById('orig-file-pid').dispatchEvent(new Event('change', { bubbles: true }));")
    time.sleep(2)

    print("Status before finish:", eval_js("document.getElementById('orig-pipeline-status')?.textContent"))
    print("Clicking Finish...")
    eval_js("document.getElementById('import-finish-btn')?.click()")
    time.sleep(5)
    print("Status after finish:", eval_js("document.getElementById('orig-pipeline-status')?.textContent"))
    ws.close()
finally:
    proc.terminate()
