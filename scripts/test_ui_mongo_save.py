import asyncio
import base64
import json
import os
import subprocess
import tempfile
import time
import requests
import websockets

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CDP_PORT = 9296
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

async def main():
    temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_mongo_{int(time.time())}")
    proc = subprocess.Popen([
        CHROME_PATH,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        f"--remote-debugging-port={CDP_PORT}",
        f"--user-data-dir={temp_dir}",
        "--window-size=1600,1050",
        "about:blank"
    ])
    time.sleep(2)

    try:
        r = requests.get(f"http://127.0.0.1:{CDP_PORT}/json", timeout=5)
        ws_url = r.json()[0]["webSocketDebuggerUrl"]
        ws = await websockets.connect(ws_url, max_size=50*1024*1024)

        req_id = 0
        async def send(method, params=None):
            nonlocal req_id
            req_id += 1
            await ws.send(json.dumps({"id": req_id, "method": method, "params": params or {}}))
            while True:
                res = json.loads(await ws.recv())
                if res.get("id") == req_id:
                    return res.get("result", {})

        async def eval_js(expr):
            r = await send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
            return r.get("result", {}).get("value")

        await send("Page.enable")
        await send("Runtime.enable")

        url = "http://127.0.0.1:7500/?role=originator&doc=1033-PR-PID-061_Rev.5&page=2&module=bom"
        print(f"Navigating to {url}...")
        await send("Page.navigate", {"url": url})
        await asyncio.sleep(4)

        # Open BOM modal
        print("Opening BOM Category Modal...")
        await eval_js("""
        (() => {
            const btn = document.getElementById("bom-cat-fused-all") || document.getElementById("bom-cat-valve-all");
            if (btn) btn.click();
        })()
        """)
        await asyncio.sleep(1)

        # Click Save to MongoDB button
        print("Clicking 'Save to MongoDB' button...")
        click_success = await eval_js("""
        (() => {
            const btn = document.getElementById("bom-modal-save-mongo-btn");
            if (btn) {
                btn.click();
                return true;
            }
            return false;
        })()
        """)
        print(f"Clicked button: {click_success}")
        assert click_success, "Could not find Save to MongoDB button"

        # Wait for API response and text change
        print("Waiting for MongoDB store confirmation...")
        btn_text = ""
        for _ in range(20):
            btn_text = await eval_js("document.getElementById('bom-modal-save-mongo-btn') ? document.getElementById('bom-modal-save-mongo-btn').textContent.trim() : ''")
            if "Stored in MongoDB" in btn_text or "Saved" in btn_text:
                print(f"✅ Success text confirmed: {btn_text}")
                break
            await asyncio.sleep(0.3)

        assert "Stored in MongoDB" in btn_text, f"Expected 'Stored in MongoDB', got '{btn_text}'"

        # Capture screenshot
        res = await send("Page.captureScreenshot", {"format": "png"})
        raw = base64.b64decode(res["data"])
        out_path = os.path.join(ARTIFACTS_DIR, "mongodb_stored_confirmation.png")
        with open(out_path, "wb") as f:
            f.write(raw)
        print(f"📸 Saved screenshot: {out_path}")

        await ws.close()
    finally:
        proc.terminate()

if __name__ == "__main__":
    asyncio.run(main())
