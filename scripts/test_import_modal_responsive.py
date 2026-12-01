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
CDP_PORT = 9298
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\95a06478-e718-4783-b3a0-c27cd2dd8cb0"

class ImportModalTester:
    def __init__(self, width=1680, height=1050):
        self.width = width
        self.height = height
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_import_resp_{int(time.time())}")
        self.proc = None
        self.ws = None
        self.req_id = 0

    def start_chrome(self):
        cmd = [
            CHROME_PATH,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--remote-debugging-port={CDP_PORT}",
            f"--user-data-dir={self.temp_dir}",
            f"--window-size={self.width},{self.height}",
            "about:blank"
        ]
        self.proc = subprocess.Popen(cmd)
        time.sleep(2.5)
        r = requests.get(f"http://127.0.0.1:{CDP_PORT}/json", timeout=5)
        pages = r.json()
        self.ws_url = pages[0]["webSocketDebuggerUrl"]
        print(f"[CDP] Connected to Chrome at {self.ws_url} ({self.width}x{self.height})")

    async def connect(self):
        self.ws = await websockets.connect(self.ws_url, max_size=50 * 1024 * 1024)
        await self.send("Page.enable")
        await self.send("Runtime.enable")
        await self.send("DOM.enable")

    async def send(self, method, params=None):
        self.req_id += 1
        msg = {"id": self.req_id, "method": method, "params": params or {}}
        await self.ws.send(json.dumps(msg))
        while True:
            resp = json.loads(await self.ws.recv())
            if resp.get("id") == self.req_id:
                return resp.get("result", {})

    async def eval_js(self, expression):
        res = await self.send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True
        })
        return res.get("result", {}).get("value")

    async def screenshot(self, filename):
        res = await self.send("Page.captureScreenshot", {"format": "png"})
        data = base64.b64decode(res["data"])
        out_path = os.path.join(ARTIFACTS_DIR, filename)
        with open(out_path, "wb") as f:
            f.write(data)
        print(f"[Screenshot] Saved: {out_path} ({len(data)} bytes)")
        return out_path

    async def set_viewport(self, width, height):
        await self.send("Emulation.setDeviceMetricsOverride", {
            "width": width,
            "height": height,
            "deviceScaleFactor": 1,
            "mobile": False
        })
        await asyncio.sleep(0.5)

    def close(self):
        if self.proc:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=3)
            except Exception:
                self.proc.kill()

async def run_test():
    tester = ImportModalTester(width=1680, height=1050)
    tester.start_chrome()
    try:
        await tester.connect()
        await tester.send("Page.navigate", {"url": "http://127.0.0.1:7500"})
        await asyncio.sleep(2.5)

        # Set user authentication directly and reload
        await tester.eval_js("""
            (() => {
                const user = { username: "Vishal. R", name: "Vishal. R", role: "originator" };
                localStorage.setItem("optimes_auth_user", JSON.stringify(user));
                localStorage.setItem("optimes_role", "originator");
                location.reload();
            })()
        """)
        await asyncio.sleep(3.0)

        # Open import modal with document '1033-PR-PID-061_Rev.5'
        print("[Test] Opening import modal with 1033-PR-PID-061_Rev.5...")
        await tester.eval_js("""
            (async () => {
                if (typeof window.openImportModal === 'function') {
                    await window.openImportModal('1033-PR-PID-061_Rev.5');
                } else {
                    const btn = document.getElementById('header-import-btn') || document.querySelector('.import-btn');
                    if (btn) btn.click();
                }
            })()
        """)
        await asyncio.sleep(2.0)

        # Fill inputs and trigger suggestion checks so status pills appear
        await tester.eval_js("""
            (() => {
                const docInput = document.getElementById('import-doc-id-input');
                const revInput = document.getElementById('import-revision-input');
                if (docInput) {
                    docInput.value = '1033-PR-PID-061';
                    docInput.dispatchEvent(new Event('input', { bubbles: true }));
                }
                if (revInput) {
                    revInput.value = 'REV_05';
                    revInput.dispatchEvent(new Event('input', { bubbles: true }));
                }
            })()
        """)
        await asyncio.sleep(1.5)

        # Measure box dimensions and spacing
        metrics = await tester.eval_js("""
            (() => {
                const modal = document.querySelector('.import-modal-container');
                const bottomCard = document.querySelector('.import-bottom-card');
                const colMeta = document.querySelector('.import-col-meta');
                const colSupporting = document.querySelector('.import-col-supporting');
                const colPid = document.querySelector('.import-col-pid');
                const thumbnails = document.querySelectorAll('.import-page-card');
                
                return {
                    modalWidth: modal ? Math.round(modal.getBoundingClientRect().width) : 0,
                    modalHeight: Math.round(modal ? modal.getBoundingClientRect().height : 0),
                    bottomCardWidth: Math.round(bottomCard ? bottomCard.getBoundingClientRect().width : 0),
                    bottomCardHeight: Math.round(bottomCard ? bottomCard.getBoundingClientRect().height : 0),
                    colMetaWidth: Math.round(colMeta ? colMeta.getBoundingClientRect().width : 0),
                    colSupportingWidth: Math.round(colSupporting ? colSupporting.getBoundingClientRect().width : 0),
                    colPidWidth: Math.round(colPid ? colPid.getBoundingClientRect().width : 0),
                    thumbnailsCount: thumbnails.length
                };
            })()
        """)
        print("[Metrics 1680x1050]:", json.dumps(metrics, indent=2))

        # Screenshot Desktop (1680x1050)
        await tester.screenshot("import_modal_responsive_desktop_1680.png")

        # Test Laptop Viewport (1366x768)
        print("[Test] Testing 1366x768 laptop viewport...")
        await tester.set_viewport(1366, 768)
        await asyncio.sleep(1.0)
        metrics_laptop = await tester.eval_js("""
            (() => {
                const modal = document.querySelector('.import-modal-container');
                const bottomCard = document.querySelector('.import-bottom-card');
                const colMeta = document.querySelector('.import-col-meta');
                return {
                    modalWidth: Math.round(modal ? modal.getBoundingClientRect().width : 0),
                    bottomCardWidth: Math.round(bottomCard ? bottomCard.getBoundingClientRect().width : 0),
                    colMetaWidth: Math.round(colMeta ? colMeta.getBoundingClientRect().width : 0)
                };
            })()
        """)
        print("[Metrics 1366x768]:", json.dumps(metrics_laptop, indent=2))
        await tester.screenshot("import_modal_responsive_laptop_1366.png")

        # Test Tablet / Compact Viewport (1024x768)
        print("[Test] Testing 1024x768 compact viewport...")
        await tester.set_viewport(1024, 768)
        await asyncio.sleep(1.0)
        await tester.screenshot("import_modal_responsive_tablet_1024.png")

        print("All tests completed successfully!")

    finally:
        tester.close()

if __name__ == "__main__":
    asyncio.run(run_test())
