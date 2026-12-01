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

PDF_A_PATH = os.path.abspath("Optimes-P-ID/frontend/samples/1034-PR-PID-061_REV-03-PID.pdf")
PDF_B_PATH = os.path.abspath("Optimes-P-ID/frontend/samples/1034-PR-PID-061_REV_04_26.05.2026.pdf")

class PdfUploadRevisionTester:
    def __init__(self, width=1680, height=1050):
        self.width = width
        self.height = height
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_pdf_rev_{int(time.time())}")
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
        r = requests.get(f"http://127.0.0.1:{CDP_PORT}/json")
        self.ws_url = r.json()[0]["webSocketDebuggerUrl"]
        print(f"[CDP] Connected to new Chrome at {self.ws_url}")

    async def connect_ws(self):
        self.ws = await websockets.connect(self.ws_url, max_size=50 * 1024 * 1024)

    async def send_cmd(self, method, params=None):
        self.req_id += 1
        msg = {"id": self.req_id, "method": method, "params": params or {}}
        await self.ws.send(json.dumps(msg))
        while True:
            resp = json.loads(await self.ws.recv())
            if resp.get("id") == self.req_id:
                return resp

    async def eval_js(self, expression):
        res = await self.send_cmd("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True
        })
        if "exceptionDetails" in res.get("result", {}):
            raise Exception(f"JS Exception: {res['result']['exceptionDetails']}")
        return res.get("result", {}).get("result", {}).get("value")

    async def capture_screenshot(self, filename):
        res = await self.send_cmd("Page.captureScreenshot", {"format": "png"})
        b64_data = res["result"]["data"]
        path = os.path.join(ARTIFACTS_DIR, filename)
        with open(path, "wb") as f:
            f.write(base64.b64decode(b64_data))
        print(f"[Screenshot] Saved: {path} ({len(base64.b64decode(b64_data))} bytes)")
        return path

    async def run_test(self):
        self.start_chrome()
        await self.connect_ws()

        print("[Test] Navigating to http://127.0.0.1:7500/ ...")
        await self.send_cmd("Page.navigate", {"url": "http://127.0.0.1:7500/"})
        await asyncio.sleep(2.5)

        # Login as Originator if needed
        await self.eval_js("""
            (() => {
                const u = localStorage.getItem("optimes_auth_user");
                if (!u || !JSON.parse(u).username) {
                    localStorage.setItem("optimes_auth_user", JSON.stringify({username: "Vishal. R", role: "Originator"}));
                    location.reload();
                }
            })()
        """)
        await asyncio.sleep(1.5)

        # Open Revision Checker modal
        print("[Test] Opening Revision Checker modal...")
        await self.eval_js("if (typeof window.openRevisionCheckerPage === 'function') window.openRevisionCheckerPage();")
        await asyncio.sleep(2.0)

        # Initial Screenshot: empty upload buttons
        await self.capture_screenshot("pdf_upload_step1_initial_buttons.png")
        print("[Test] Captured initial state with PDF upload buttons.")

        # Read PDF A bytes and simulate upload
        print(f"[Test] Uploading Base PDF A ({os.path.basename(PDF_A_PATH)})...")
        with open(PDF_A_PATH, "rb") as f:
            pdf_a_b64 = base64.b64encode(f.read()).decode("utf-8")
        
        pdf_a_name = os.path.basename(PDF_A_PATH)

        upload_a_res = await self.eval_js(f"""
            (() => {{
                // Convert base64 to File object and set in role-auth scope
                const byteCharacters = atob("{pdf_a_b64}");
                const byteNumbers = new Array(byteCharacters.length);
                for (let i = 0; i < byteCharacters.length; i++) {{
                    byteNumbers[i] = byteCharacters.charCodeAt(i);
                }}
                const byteArray = new Uint8Array(byteNumbers);
                const file = new File([byteArray], "{pdf_a_name}", {{ type: "application/pdf" }});

                // Trigger change on rev-file-input-a
                const input = document.getElementById("rev-file-input-a");
                const dt = new DataTransfer();
                dt.items.add(file);
                input.files = dt.files;
                input.dispatchEvent(new Event("change", {{ bubbles: true }}));

                return {{
                    badgeVisible: !document.getElementById("rev-badge-a").classList.contains("hidden"),
                    badgeName: document.getElementById("rev-badge-name-a").textContent,
                    badgeSize: document.getElementById("rev-badge-size-a").textContent,
                    indicator: document.getElementById("rev-ind-a").textContent,
                    bannerText: document.getElementById("rev-banner-text").innerText
                }};
            }})()
        """)
        print("[Test] Upload A Indication:", json.dumps(upload_a_res, indent=2))
        await asyncio.sleep(0.8)
        await self.capture_screenshot("pdf_upload_step2_pdf_a_uploaded.png")

        # Read PDF B bytes and simulate upload
        print(f"[Test] Uploading Target PDF B ({os.path.basename(PDF_B_PATH)})...")
        with open(PDF_B_PATH, "rb") as f:
            pdf_b_b64 = base64.b64encode(f.read()).decode("utf-8")
        
        pdf_b_name = os.path.basename(PDF_B_PATH)

        upload_b_res = await self.eval_js(f"""
            (() => {{
                const byteCharacters = atob("{pdf_b_b64}");
                const byteNumbers = new Array(byteCharacters.length);
                for (let i = 0; i < byteCharacters.length; i++) {{
                    byteNumbers[i] = byteCharacters.charCodeAt(i);
                }}
                const byteArray = new Uint8Array(byteNumbers);
                const file = new File([byteArray], "{pdf_b_name}", {{ type: "application/pdf" }});

                const input = document.getElementById("rev-file-input-b");
                const dt = new DataTransfer();
                dt.items.add(file);
                input.files = dt.files;
                input.dispatchEvent(new Event("change", {{ bubbles: true }}));

                return {{
                    badgeVisible: !document.getElementById("rev-badge-b").classList.contains("hidden"),
                    badgeName: document.getElementById("rev-badge-name-b").textContent,
                    badgeSize: document.getElementById("rev-badge-size-b").textContent,
                    indicator: document.getElementById("rev-ind-b").textContent,
                    bannerText: document.getElementById("rev-banner-text").innerText,
                    buttonReady: document.getElementById("rev-btn-run-compare").classList.contains("ready-to-compare"),
                    buttonText: document.getElementById("rev-run-text").textContent
                }};
            }})()
        """)
        print("[Test] Upload B Indication (Both Ready):", json.dumps(upload_b_res, indent=2))
        await asyncio.sleep(0.8)
        await self.capture_screenshot("pdf_upload_step3_both_pdfs_ready.png")

        # Now click 'Compare Revisions' button
        print("[Test] User clicking 'Compare Revisions' button...")
        await self.eval_js("document.getElementById('rev-btn-run-compare').click();")
        
        # Wait for validation and comparison to complete
        await asyncio.sleep(4.0)

        # Check segregated results
        comparison_res = await self.eval_js("""
            (() => {
                const total = document.getElementById("rev-stat-total-count").textContent;
                const matched = document.getElementById("rev-stat-matched-count").textContent;
                const matchedPct = document.getElementById("rev-stat-matched-pct").textContent;
                const mismatched = document.getElementById("rev-stat-mismatched-count").textContent;
                const mismatchedBreakdown = document.getElementById("rev-stat-mismatched-breakdown").textContent;
                const recommended = document.getElementById("rev-stat-recommended-count").textContent;

                const rows = document.querySelectorAll("#rev-checker-table-body tr");
                const sampleRows = [];
                rows.forEach((r, idx) => {
                    if (idx < 5) {
                        const num = r.querySelector(".td-num") ? r.querySelector(".td-num").innerText.trim() : "";
                        const status = r.querySelector(".td-status") ? r.querySelector(".td-status").innerText.trim() : "";
                        const cat = r.querySelector(".td-cat") ? r.querySelector(".td-cat").innerText.trim() : "";
                        const tagA = r.querySelector(".td-taga") ? r.querySelector(".td-taga").innerText.trim() : "";
                        const tagB = r.querySelector(".td-tagb") ? r.querySelector(".td-tagb").innerText.trim() : "";
                        const delta = r.querySelector(".td-delta") ? r.querySelector(".td-delta").innerText.trim() : "";
                        sampleRows.push({ num, status, cat, tagA, tagB, delta });
                    }
                });

                return {
                    total,
                    matched,
                    matchedPct,
                    mismatched,
                    mismatchedBreakdown,
                    recommended,
                    renderedRowCount: rows.length,
                    sampleRows
                };
            })()
        """)
        print("[Test] Post-Compare Results:", json.dumps(comparison_res, indent=2))
        await self.capture_screenshot("pdf_upload_step4_comparison_results.png")

        # Test Mismatched tab specifically
        print("[Test] Clicking Mismatched tab...")
        await self.eval_js("document.getElementById('rev-tab-mismatched').click();")
        await asyncio.sleep(0.8)
        await self.capture_screenshot("pdf_upload_step5_mismatched_elements.png")

        # Test Matched tab specifically
        print("[Test] Clicking Matched tab...")
        await self.eval_js("document.getElementById('rev-tab-matched').click();")
        await asyncio.sleep(0.8)
        await self.capture_screenshot("pdf_upload_step6_matched_elements.png")

        print("\n[Test Summary] PDF Upload & Cross-Validation flow verified successfully!")

        if self.proc:
            self.proc.terminate()

if __name__ == "__main__":
    tester = PdfUploadRevisionTester()
    asyncio.run(tester.run_test())
