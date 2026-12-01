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
CDP_PORT = 9299
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\95a06478-e718-4783-b3a0-c27cd2dd8cb0"

class ValidationModalTester:
    def __init__(self, width=1680, height=1050):
        self.width = width
        self.height = height
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_val_mod_{int(time.time())}")
        self.proc = None
        self.ws = None
        self.req_id = 0

    def start_chrome(self):
        try:
            r = requests.get(f"http://127.0.0.1:{CDP_PORT}/json", timeout=2)
            pages = r.json()
            self.ws_url = pages[0]["webSocketDebuggerUrl"]
            print(f"[CDP] Attached to existing Chrome at {self.ws_url}")
            return
        except Exception:
            pass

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
        print(f"[CDP] Connected to new Chrome at {self.ws_url}")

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
            resp = await self.ws.recv()
            data = json.loads(resp)
            if data.get("id") == self.req_id:
                return data

    async def eval_js(self, expression):
        res = await self.send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True
        })
        return res.get("result", {}).get("result", {}).get("value")

    async def screenshot(self, filename):
        res = await self.send("Page.captureScreenshot", {"format": "png"})
        b64 = res.get("result", {}).get("data", "")
        out_path = os.path.join(ARTIFACTS_DIR, filename)
        with open(out_path, "wb") as f:
            f.write(base64.b64decode(b64))
        print(f"[Screenshot] Saved: {out_path} ({len(b64)} bytes)")
        return out_path

    async def run(self):
        self.start_chrome()
        await self.connect()

        print("[Test] Navigating to http://127.0.0.1:7500/ ...")
        await self.send("Page.navigate", {"url": "http://127.0.0.1:7500/"})
        await asyncio.sleep(2.0)

        # Login as originator
        await self.eval_js("""
        (() => {
            localStorage.setItem("optimes_auth_user", JSON.stringify({username: "Vishal. R", role: "Originator"}));
            location.reload();
        })()
        """)
        await asyncio.sleep(3.0)

        # Open Validation Modal
        print("[Test] Triggering openValidationReportPage()...")
        await self.eval_js("""
        (() => {
            if (typeof window.openValidationReportPage === "function") {
                window.openValidationReportPage();
            }
        })()
        """)
        await asyncio.sleep(2.0)

        # Verify state
        modal_state = await self.eval_js("""
        (() => {
            const overlay = document.getElementById("validation-modal-overlay");
            const isVisible = overlay && !overlay.classList.contains("hidden") && overlay.style.display !== "none";
            const titleEl = document.getElementById("val-modal-title");
            const refCount = document.getElementById("val-stat-ref-count")?.textContent;
            const bomCount = document.getElementById("val-stat-bom-count")?.textContent;
            const matchedCount = document.getElementById("val-stat-matched-count")?.textContent;
            const missingBom = document.getElementById("val-stat-missing-bom-count")?.textContent;
            const missingRef = document.getElementById("val-stat-missing-ref-count")?.textContent;
            
            const rows = Array.from(document.querySelectorAll("#val-checker-table-body tr")).map(tr => {
                const tds = tr.querySelectorAll("td");
                return {
                    num: tds[0]?.textContent?.trim(),
                    status: tds[1]?.textContent?.trim(),
                    cat: tds[2]?.textContent?.trim(),
                    tag: tds[3]?.textContent?.trim()
                };
            });

            return {
                modalVisible: isVisible,
                title: titleEl?.textContent?.trim(),
                refCount,
                bomCount,
                matchedCount,
                missingBom,
                missingRef,
                totalRows: rows.length,
                sampleRows: rows.slice(0, 5)
            };
        })()
        """)

        print(f"[Test] Validation Modal State:\n{json.dumps(modal_state, indent=2)}")

        # Capture Screenshot 1 recreated!
        await self.screenshot("validation_checker_modal_recreated.png")

        # Test Custom Validation Reference Upload
        print("[Test] Testing custom validator CSV upload...")
        upload_state = await self.eval_js("""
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
            
            // Set uploadedValidatorFile and execute
            if (typeof window.executeReconciliation === "function") {
                await window.executeReconciliation(file);
            } else {
                const fileInput = document.getElementById("val-ref-file-input");
                const dt = new DataTransfer();
                dt.items.add(file);
                fileInput.files = dt.files;
                fileInput.dispatchEvent(new Event("change", { bubbles: true }));
                await new Promise(r => setTimeout(r, 1500));
            }

            return {
                refCount: document.getElementById("val-stat-ref-count")?.textContent,
                bomCount: document.getElementById("val-stat-bom-count")?.textContent,
                matchedCount: document.getElementById("val-stat-matched-count")?.textContent,
                missingBom: document.getElementById("val-stat-missing-bom-count")?.textContent,
                missingRef: document.getElementById("val-stat-missing-ref-count")?.textContent,
                firstRowTag: document.querySelector("#val-checker-table-body tr .td-tag")?.textContent?.trim()
            };
        })()
        """)
        print(f"[Test] Custom Upload State:\n{json.dumps(upload_state, indent=2)}")
        await self.screenshot("validation_checker_custom_upload.png")

        # Test closing modal
        print("[Test] Testing close button...")
        await self.eval_js("""
        (() => {
            const closeBtn = document.getElementById("val-modal-close-btn");
            if (closeBtn) closeBtn.click();
        })()
        """)
        await asyncio.sleep(0.5)

        is_closed = await self.eval_js("""
        (() => {
            const overlay = document.getElementById("validation-modal-overlay");
            return overlay ? overlay.classList.contains("hidden") : true;
        })()
        """)
        print(f"[Test] Modal closed properly: {is_closed}")

        if self.proc:
            self.proc.terminate()

if __name__ == "__main__":
    tester = ValidationModalTester()
    asyncio.run(tester.run())
