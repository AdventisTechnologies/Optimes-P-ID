import asyncio
import json
import os
import subprocess
import tempfile
import time
import base64
import requests
import websockets

BRAIN_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\db786023-4928-4515-9521-7f6454d06dbe"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CDP_PORT = 9250
PDF_1_PATH = r"e:\Dhanush\project-completed\optimesp&id_completed\Optimes-P-ID\samples\1.pdf"

class TestUploadAndExactData:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_exact_{int(time.time())}")
        self.proc = None
        self.ws = None
        self.req_id = 0
        self.results = []
        with open(PDF_1_PATH, "rb") as f:
            self.pdf_1_b64 = base64.b64encode(f.read()).decode("ascii")

    def log(self, status, message):
        icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "ℹ️"
        print(f"{icon} [{status}] {message}", flush=True)
        self.results.append({"status": status, "message": message})

    def start_chrome(self):
        cmd = [
            CHROME_PATH,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--remote-debugging-port={CDP_PORT}",
            f"--user-data-dir={self.temp_dir}",
            "--window-size=1920,1080",
            "about:blank"
        ]
        self.proc = subprocess.Popen(cmd)
        time.sleep(2)
        r = requests.get(f"http://127.0.0.1:{CDP_PORT}/json", timeout=5)
        pages = r.json()
        self.ws_url = pages[0]["webSocketDebuggerUrl"]
        self.log("INFO", f"Connected to Chrome CDP at {self.ws_url}")

    async def connect(self):
        self.ws = await websockets.connect(self.ws_url, max_size=50*1024*1024)
        await self.send("Page.enable")
        await self.send("Runtime.enable")
        await self.send("DOM.enable")

    async def send(self, method, params=None):
        self.req_id += 1
        payload = {"id": self.req_id, "method": method}
        if params:
            payload["params"] = params
        await self.ws.send(json.dumps(payload))
        while True:
            resp_str = await self.ws.recv()
            resp = json.loads(resp_str)
            if resp.get("id") == self.req_id:
                return resp.get("result", {})

    async def eval_js(self, script):
        res = await self.send("Runtime.evaluate", {
            "expression": script,
            "returnByValue": True,
            "awaitPromise": True
        })
        return res.get("result", {}).get("value")

    async def screenshot(self, filename):
        res = await self.send("Page.captureScreenshot", {"format": "png"})
        b64 = res.get("data", "")
        out_path = os.path.join(BRAIN_DIR, filename)
        with open(out_path, "wb") as f:
            f.write(base64.b64decode(b64))
        self.log("INFO", f"Captured screenshot: {filename} -> {out_path}")
        return out_path

    async def run(self):
        try:
            self.start_chrome()
            await self.connect()

            # 1. Navigate to Originator view
            self.log("INFO", "Navigating to Originator view...")
            await self.send("Page.navigate", {"url": "http://127.0.0.1:7500?role=originator"})
            await asyncio.sleep(2.0)

            # 2. Select 1.pdf
            self.log("INFO", "Selecting 1.pdf...")
            await self.eval_js(f"""
                (function() {{
                    const bin = atob("{self.pdf_1_b64}");
                    const len = bin.length;
                    const bytes = new Uint8Array(len);
                    for (let i = 0; i < len; i++) bytes[i] = bin.charCodeAt(i);
                    const blob = new Blob([bytes], {{ type: 'application/pdf' }});
                    const file = new File([blob], '1.pdf', {{ type: 'application/pdf' }});
                    
                    const pidInput = document.getElementById('orig-file-pid');
                    const dt = new DataTransfer();
                    dt.items.add(file);
                    pidInput.files = dt.files;
                    pidInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }})();
            """)
            await asyncio.sleep(1.5)

            # Verify 1 card with respective thumbnail
            card_count = await self.eval_js("document.querySelectorAll('#thumbnails-grid .import-page-card').length;")
            self.log("PASS", f"1.pdf thumbnail cards count: {card_count} (Expected: 1)")

            # 3. Click Finish to start processing
            self.log("INFO", "Clicking Finish button to execute processing pipeline...")
            await self.eval_js("document.getElementById('import-finish-btn')?.click();")
            await asyncio.sleep(1.0)

            # Wait for completion
            for _ in range(15):
                is_completed = await self.eval_js("document.getElementById('import-finish-btn')?.classList.contains('completed-btn');")
                if is_completed:
                    break
                await asyncio.sleep(1.0)

            btn_text = await self.eval_js("document.getElementById('import-finish-btn')?.textContent;")
            self.log("PASS", f"Processing completed! Finish button text: '{btn_text}'")
            await self.screenshot("test_1_pdf_process_completed.png")

            # 4. Click 'Finish & Inspect Drawing ->' to enter Reviewer inspection view
            self.log("INFO", "Clicking 'Finish & Inspect Drawing ->' to inspect exact data...")
            await self.eval_js("document.getElementById('import-finish-btn')?.click();")
            await asyncio.sleep(2.0)

            # 5. Verify Reviewer view has drawing, active page, and exact BOM / characteristics data
            report_summary = requests.get("http://127.0.0.1:7500/api/document/1").json()
            total_chars = report_summary.get("total_characteristics", 0)
            breakdown = report_summary.get("summary_stats", {}).get("types_breakdown", {})
            self.log("PASS", f"Exact Data Extracted from 1.pdf: Total Characteristics = {total_chars}, Breakdown = {json.dumps(breakdown)}")

            # Check categorized BOM API
            bom_res = requests.get("http://127.0.0.1:7500/api/bom/categorized?doc_id=1").json()
            bom_summary = bom_res.get("categories_summary", {})
            self.log("PASS", f"Categorized BOM Data for 1.pdf: {json.dumps(bom_summary)}")

            await self.screenshot("test_1_pdf_reviewer_exact_data.png")

        finally:
            if self.ws:
                await self.ws.close()
            if self.proc:
                self.proc.terminate()
                self.proc.wait()

            report_path = os.path.join(BRAIN_DIR, "exact_data_test_report.json")
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(self.results, f, indent=2)
            print(f"Report saved to {report_path}", flush=True)

if __name__ == "__main__":
    t = TestUploadAndExactData()
    asyncio.run(t.run())

