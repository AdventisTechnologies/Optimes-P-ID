import json
import os
import sys
import time
import subprocess
import urllib.request
import websocket
import base64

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
    ws = websocket.create_connection(page_tab["webSocketDebuggerUrl"], timeout=20)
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
                if "upload" in req.get("url", "") or "process" in req.get("url", "") or "mongo" in req.get("url", ""):
                    print(f"[Network Req] {req.get('method')} {req.get('url')}")
            elif res.get("method") == "Runtime.consoleAPICalled":
                args = res.get("params", {}).get("args", [])
                vals = [str(a.get("value")) for a in args]
                print("[Console]", " ".join(vals))

    def eval_js(expr):
        return send("Runtime.evaluate", {"expression": expr, "returnByValue": True}).get("result", {}).get("value")

    send("Page.enable")
    send("Network.enable")
    send("Runtime.enable")
    send("DOM.enable")
    send("Page.navigate", {"url": "http://127.0.0.1:7500"})
    time.sleep(2)

    # 1. Login as Originator
    print("\n--- STEP 1: LOGIN AS ORIGINATOR ---")
    eval_js("""
        document.getElementById('login-username').value='Originator';
        document.getElementById('login-password').value='123';
        document.getElementById('login-submit-btn').click();
    """)
    time.sleep(1)

    # 2. Upload Test2.pdf directly via first import section (#orig-file-pid)
    print("\n--- STEP 2: SELECT FILE ON FIRST IMPORT SECTION (#orig-file-pid) ---")
    doc = send("DOM.getDocument")
    pid_input = send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#orig-file-pid"})
    test2_pdf = os.path.abspath(r"Optimes-P-ID\samples\Test2.pdf")
    print(f"Setting file path: {test2_pdf}")
    send("DOM.setFileInputFiles", {"nodeId": pid_input["nodeId"], "files": [test2_pdf]})
    time.sleep(2)

    status_before = eval_js("document.getElementById('orig-pipeline-status')?.textContent")
    modal_open = eval_js("!document.getElementById('import-modal-overlay')?.classList.contains('hidden')")
    selected_doc_id = eval_js("document.getElementById('import-doc-id-input')?.value")
    print(f"Modal Open: {modal_open}")
    print(f"Import Doc ID: '{selected_doc_id}'")
    print(f"Status Msg: '{status_before}'")

    # 3. Click Finish button
    print("\n--- STEP 3: CLICK FINISH BUTTON ---")
    eval_js("document.getElementById('import-finish-btn')?.click()")
    
    # Wait for processing to complete
    for _ in range(12):
        time.sleep(1)
        st = eval_js("document.getElementById('orig-pipeline-status')?.textContent")
        if "Completed" in (st or ""):
            print(f"Completed early! Status: {st}")
            break
        print(f"Waiting... Status: {st}")

    final_status = eval_js("document.getElementById('orig-pipeline-status')?.textContent")
    print(f"\nFinal Pipeline Status: '{final_status}'")
    assert "Error: Failed to fetch" not in final_status, "ERROR: Still saw Failed to fetch!"
    print("SUCCESS: No 'Failed to fetch' error!")

    # Capture screenshot of completed import modal / status
    shot = send("Page.captureScreenshot")
    out_dir = os.path.abspath(r"Optimes-P-ID\scratch")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "test2_import_completed.png"), "wb") as f:
        f.write(base64.b64decode(shot["data"]))
    print(f"Saved {os.path.join(out_dir, 'test2_import_completed.png')}")

    # 4. Click 'Finish & Inspect Drawing ->' to enter Reviewer view
    print("\n--- STEP 4: TRANSITION TO REVIEWER INSPECTION ---")
    eval_js("document.getElementById('import-finish-btn')?.click()")
    time.sleep(2)

    current_role = eval_js("document.getElementById('nav-user-role-badge')?.textContent")
    print(f"Active Role in UI: '{current_role}'")

    # Capture final reviewer view screenshot
    shot2 = send("Page.captureScreenshot")
    with open(os.path.join(out_dir, "test2_reviewer_view.png"), "wb") as f:
        f.write(base64.b64decode(shot2["data"]))
    print(f"Saved {os.path.join(out_dir, 'test2_reviewer_view.png')}")

    ws.close()
finally:
    proc.terminate()
