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
CDP_PORT = 9291

async def main():
    temp_dir = tempfile.mkdtemp()
    proc = subprocess.Popen([
        CHROME_PATH, "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--remote-debugging-port={CDP_PORT}", f"--user-data-dir={temp_dir}",
        "--window-size=1680,1050", "about:blank"
    ])
    time.sleep(2.5)

    try:
        r = requests.get(f"http://127.0.0.1:{CDP_PORT}/json", timeout=5).json()
        ws = await websockets.connect(r[0]["webSocketDebuggerUrl"], max_size=50*1024*1024)
        await ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
        await ws.send(json.dumps({"id": 2, "method": "Runtime.enable"}))
        await ws.send(json.dumps({
            "id": 3,
            "method": "Page.navigate",
            "params": {"url": "http://127.0.0.1:7500/?role=originator"}
        }))
        await asyncio.sleep(3.5)

        # Switch to editing module
        switch_js = """
        (() => {
            const opt = document.querySelector('.module-select-opt[data-module="editing"]');
            if (opt) opt.click();
            return {
                title: document.getElementById('current-module-title')?.textContent,
                addTag: !!document.getElementById('edit-tool-add-tag'),
                boxDetect: !!document.getElementById('edit-tool-box'),
                autoLink: !!document.getElementById('edit-tool-relink'),
                refresh: !!document.getElementById('edit-tool-re-ocr'),
                confSlider: !!document.getElementById('conf-threshold-slider')
            };
        })()
        """
        await ws.send(json.dumps({
            "id": 4,
            "method": "Runtime.evaluate",
            "params": {"expression": switch_js, "returnByValue": True}
        }))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 4:
                print("Switch to Editing result:", json.dumps(msg["result"]["result"]["value"], indent=2))
                break

        await asyncio.sleep(1.5)

        # Get sidebar rect
        rect_js = """
        (() => {
            const sidebar = document.querySelector('.sidebar-container');
            const rect = sidebar.getBoundingClientRect();
            return { x: rect.x, y: rect.y, width: rect.width, height: rect.height };
        })()
        """
        await ws.send(json.dumps({
            "id": 5,
            "method": "Runtime.evaluate",
            "params": {"expression": rect_js, "returnByValue": True}
        }))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 5:
                clip = msg["result"]["result"]["value"]
                print("Sidebar rect:", clip)
                break

        # Capture screenshot
        await ws.send(json.dumps({
            "id": 6,
            "method": "Page.captureScreenshot",
            "params": {"clip": {"x": clip["x"], "y": clip["y"], "width": clip["width"], "height": min(850, clip["height"]), "scale": 1}}
        }))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 6:
                img_data = base64.b64decode(msg["result"]["data"])
                out_path = r"Optimes-P-ID\frontend\assets\screenshots\editing_section_sidebar.png"
                with open(out_path, "wb") as f:
                    f.write(img_data)
                print("Saved screenshot:", out_path)
                break

        await ws.close()
    finally:
        proc.terminate()

if __name__ == "__main__":
    asyncio.run(main())
