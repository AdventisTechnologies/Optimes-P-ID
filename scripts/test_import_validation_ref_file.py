import asyncio
import base64
import json
import os
import requests
import websockets

CDP_PORT = 9299
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\95a06478-e718-4783-b3a0-c27cd2dd8cb0"

async def test_file_upload():
    r = requests.get(f"http://127.0.0.1:{CDP_PORT}/json")
    ws_url = r.json()[0]["webSocketDebuggerUrl"]
    ws = await websockets.connect(ws_url, max_size=50 * 1024 * 1024)

    req_id = 0
    async def call(method, params=None):
        nonlocal req_id
        req_id += 1
        msg = {"id": req_id, "method": method, "params": params or {}}
        await ws.send(json.dumps(msg))
        while True:
            resp = json.loads(await ws.recv())
            if resp.get("id") == req_id:
                return resp

    await call("Page.enable")
    await call("Runtime.enable")

    # Trigger custom CSV upload in frontend
    upload_res = await call("Runtime.evaluate", {
        "expression": """
        (async () => {
            const csvData = `Tag,Category,Description,Size/Spec,Sheet
BAV-01-1001,VALVE,Ball Valve #01-1001,50 NB,2
BAV-01-1002,VALVE,Ball Valve #01-1002,50 NB,2
BFV-01-1001,VALVE,Butterfly Valve #01-1001,80 NB,2
BFV-01-1002,VALVE,Butterfly Valve #01-1002,80 NB,2
CV-01-1001,VALVE,Control Valve #01-1001,25 NB,2
NEW-VALVE-999,VALVE,Custom Test Valve,50 NB,2`;

            const blob = new Blob([csvData], { type: "text/csv" });
            const file = new File([blob], "custom_test_validator.csv", { type: "text/csv" });
            
            const fileInput = document.getElementById("val-ref-file-input");
            const dt = new DataTransfer();
            dt.items.add(file);
            fileInput.files = dt.files;
            fileInput.dispatchEvent(new Event("change", { bubbles: true }));
            
            // Wait 1.5s for reconciliation to complete
            await new Promise(r => setTimeout(r, 1500));

            return {
                refCount: document.getElementById("val-stat-ref-count")?.textContent,
                bomCount: document.getElementById("val-stat-bom-count")?.textContent,
                matchedCount: document.getElementById("val-stat-matched-count")?.textContent,
                missingBom: document.getElementById("val-stat-missing-bom-count")?.textContent,
                missingRef: document.getElementById("val-stat-missing-ref-count")?.textContent,
                firstRowTag: document.querySelector("#val-checker-table-body tr .td-tag")?.textContent?.trim()
            };
        })()
        """,
        "returnByValue": True,
        "awaitPromise": True
    })

    print("[Upload Test Result]:", json.dumps(upload_res.get("result", {}).get("result", {}).get("value"), indent=2))

    # Take screenshot of the newly uploaded custom validation
    res = await call("Page.captureScreenshot", {"format": "png"})
    b64 = res.get("result", {}).get("data", "")
    out_path = os.path.join(ARTIFACTS_DIR, "validation_checker_custom_upload.png")
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(b64))
    print(f"[Screenshot] Saved custom upload screenshot: {out_path}")

    await ws.close()

if __name__ == "__main__":
    asyncio.run(test_file_upload())
