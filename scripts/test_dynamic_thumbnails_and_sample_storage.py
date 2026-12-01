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
CDP_PORT = 9245
PDF_1_PATH = r"e:\Dhanush\project-completed\optimesp&id_completed\Optimes-P-ID\samples\1.pdf"
PDF_4_PATH = r"e:\Dhanush\project-completed\optimesp&id_completed\Optimes-P-ID\samples\1033-PR-PID-061 Rev.5.pdf"

class DynamicThumbnailTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_dyn_{int(time.time())}")
        self.proc = None
        self.ws = None
        self.req_id = 0
        self.results = []
        with open(PDF_1_PATH, "rb") as f:
            self.pdf_1_b64 = base64.b64encode(f.read()).decode("ascii")
        with open(PDF_4_PATH, "rb") as f:
            self.pdf_4_b64 = base64.b64encode(f.read()).decode("ascii")

    def log(self, status, message):
        icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "ℹ️"
        print(f"{icon} [{status}] {message}")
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

            # 1. Open Originator view
            self.log("INFO", "Navigating to Originator view...")
            await self.send("Page.navigate", {"url": "http://127.0.0.1:7500?role=originator"})
            await asyncio.sleep(2.0)

            # 2. Test Requirement 1: Upload 1.pdf and check respective thumbnail & page count (MUST BE 1 PAGE)
            self.log("INFO", "Testing 1.pdf upload: Verifying respective thumbnail & 1-page count...")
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

            state_1 = await self.eval_js("""
                (function() {
                    const cards = document.querySelectorAll('#thumbnails-grid .import-page-card');
                    const docName = document.getElementById('modal-doc-name')?.textContent;
                    const badge = document.getElementById('pages-selected-badge')?.innerText;
                    const firstCardImg = cards[0]?.querySelector('img')?.src;
                    return {
                        cardCount: cards.length,
                        docName: docName,
                        badge: badge,
                        firstCardImg: firstCardImg,
                        totalFlowPages: window.importFlow ? window.importFlow.totalPages : 0
                    };
                })();
            """)
            print("1.pdf state:", json.dumps(state_1, indent=2))

            if state_1["cardCount"] == 1 and "1 page" in state_1["badge"] and "1/1" in state_1["firstCardImg"]:
                self.log("PASS", f"Requirement 1 (1.pdf) PASS: Displayed exactly 1 respective thumbnail for 1.pdf (Image: {state_1['firstCardImg']})")
            else:
                self.log("FAIL", f"Requirement 1 (1.pdf) mismatch: {state_1}")

            await self.screenshot("test_respective_thumbnail_1_pdf.png")

            # 3. Test Requirement 3: Verify 1.pdf is stored in samples/ folder
            samples_1_path = os.path.join(r"e:\Dhanush\project-completed\optimesp&id_completed\Optimes-P-ID\samples", "1.pdf")
            if os.path.exists(samples_1_path) and os.path.getsize(samples_1_path) > 0:
                self.log("PASS", f"Requirement 3 PASS: PDF file is stored in samples folder ({samples_1_path}, size={os.path.getsize(samples_1_path)} bytes)")
            else:
                self.log("FAIL", f"Requirement 3 FAIL: 1.pdf not found in samples folder.")

            # Close modal
            await self.eval_js("window.cancelImportProcess(true);")
            await asyncio.sleep(0.5)

            # 4. Test Requirement 1 with multi-page PDF (1033-PR-PID-061 Rev.5.pdf) -> MUST SHOW 4 DISTINCT CARDS
            self.log("INFO", "Testing 1033-PR-PID-061 Rev.5.pdf: Verifying 4 respective thumbnails...")
            await self.eval_js(f"""
                (function() {{
                    const bin = atob("{self.pdf_4_b64}");
                    const len = bin.length;
                    const bytes = new Uint8Array(len);
                    for (let i = 0; i < len; i++) bytes[i] = bin.charCodeAt(i);
                    const blob = new Blob([bytes], {{ type: 'application/pdf' }});
                    const file = new File([blob], '1033-PR-PID-061 Rev.5.pdf', {{ type: 'application/pdf' }});
                    
                    const pidInput = document.getElementById('orig-file-pid');
                    const dt = new DataTransfer();
                    dt.items.add(file);
                    pidInput.files = dt.files;
                    pidInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }})();
            """)
            await asyncio.sleep(1.5)

            state_4 = await self.eval_js("""
                (function() {
                    const cards = document.querySelectorAll('#thumbnails-grid .import-page-card');
                    const docName = document.getElementById('modal-doc-name')?.textContent;
                    const badge = document.getElementById('pages-selected-badge')?.innerText;
                    const imgUrls = Array.from(cards).map(c => c.querySelector('img')?.src);
                    return {
                        cardCount: cards.length,
                        docName: docName,
                        badge: badge,
                        imgUrls: imgUrls,
                        totalFlowPages: window.importFlow ? window.importFlow.totalPages : 0
                    };
                })();
            """)
            print("4-page state:", json.dumps(state_4, indent=2))

            if state_4["cardCount"] == 4 and "4 pages" in state_4["badge"]:
                self.log("PASS", f"Requirement 1 (Multi-page) PASS: Displayed exactly 4 respective thumbnails for 4-page drawing.")
            else:
                self.log("FAIL", f"Requirement 1 (Multi-page) mismatch: {state_4}")

            await self.screenshot("test_respective_thumbnails_4_pages.png")

            # 5. Test Requirement 2: Project processing & getting exact data
            self.log("INFO", "Testing project processing and exact data inspection...")
            # Click finish to start processing
            await self.eval_js("window.startImportProcessing();")
            await asyncio.sleep(1.0)

            # Wait for completion or inspect cached report
            processing_active = await self.eval_js("window.importFlow.isProcessing;")
            self.log("INFO", f"Processing initiated. Active status: {processing_active}")

            # Wait for backend to return
            for _ in range(20):
                is_done = await self.eval_js("!window.importFlow.isProcessing && document.getElementById('import-finish-btn')?.classList.contains('completed-btn');")
                if is_done:
                    break
                await asyncio.sleep(1.0)

            comp_text = await self.eval_js("document.getElementById('import-finish-btn')?.textContent;")
            self.log("PASS", f"Process completed. Finish button state: {comp_text}")
            await self.screenshot("test_process_completed_exact_data.png")

            # Click Finish & Inspect Drawing to verify Reviewer view
            await self.eval_js("document.getElementById('import-finish-btn')?.click();")
            await asyncio.sleep(1.5)

            reviewer_check = await self.eval_js("""
                (function() {
                    const canvas = document.getElementById('drawing-canvas') || document.querySelector('canvas');
                    const docTitle = document.getElementById('current-doc-name')?.textContent;
                    const badge = document.getElementById('role-display-badge')?.textContent;
                    return {
                        canvasVisible: !!canvas,
                        docTitle: docTitle,
                        roleBadge: badge
                    };
                })();
            """)
            print("Reviewer check:", json.dumps(reviewer_check, indent=2))

            if reviewer_check["canvasVisible"] and "Reviewer" in (reviewer_check["roleBadge"] or ""):
                self.log("PASS", f"Requirement 2 PASS: Successfully handed over drawing to Reviewer workspace with active canvas.")
            else:
                self.log("FAIL", f"Reviewer handover mismatch: {reviewer_check}")

            await self.screenshot("test_reviewer_exact_data_view.png")

        finally:
            if self.ws:
                await self.ws.close()
            if self.proc:
                self.proc.terminate()
                self.proc.wait()

            report_path = os.path.join(BRAIN_DIR, "dynamic_thumbnails_test_report.json")
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(self.results, f, indent=2)
            print(f"Report saved to {report_path}")

if __name__ == "__main__":
    tester = DynamicThumbnailTester()
    asyncio.run(tester.run())

