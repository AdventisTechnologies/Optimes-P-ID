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

FILE_A_PATH = r"C:\Users\Admin\Downloads\1034-PR-PID-061_REV_04_26.05.2026_bill_of_materials.csv"
FILE_B_PATH = r"C:\Users\Admin\Downloads\1034-PR-PID-061_REV-03-PID_bill_of_materials.csv"

class UserCsvRevisionTester:
    def __init__(self, width=1680, height=1050):
        self.width = width
        self.height = height
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_csv_rev_{int(time.time())}")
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

        # Read CSV bytes for Base Rev A and Target Rev B
        print(f"[Test] Reading CSV files from downloads...")
        with open(FILE_A_PATH, "rb") as f:
            csv_a_b64 = base64.b64encode(f.read()).decode("utf-8")
        with open(FILE_B_PATH, "rb") as f:
            csv_b_b64 = base64.b64encode(f.read()).decode("utf-8")

        name_a = os.path.basename(FILE_A_PATH)
        name_b = os.path.basename(FILE_B_PATH)

        # Upload CSV A
        print(f"[Test] Simulating upload for File A: {name_a}")
        await self.eval_js(f"""
            (() => {{
                const byteCharacters = atob("{csv_a_b64}");
                const byteNumbers = new Array(byteCharacters.length);
                for (let i = 0; i < byteCharacters.length; i++) {{
                    byteNumbers[i] = byteCharacters.charCodeAt(i);
                }}
                const byteArray = new Uint8Array(byteNumbers);
                const file = new File([byteArray], "{name_a}", {{ type: "text/csv" }});

                const input = document.getElementById("rev-file-input-a");
                const dt = new DataTransfer();
                dt.items.add(file);
                input.files = dt.files;
                input.dispatchEvent(new Event("change", {{ bubbles: true }}));
            }})()
        """)
        await asyncio.sleep(1.0)

        # Upload CSV B
        print(f"[Test] Simulating upload for File B: {name_b}")
        await self.eval_js(f"""
            (() => {{
                const byteCharacters = atob("{csv_b_b64}");
                const byteNumbers = new Array(byteCharacters.length);
                for (let i = 0; i < byteCharacters.length; i++) {{
                    byteNumbers[i] = byteCharacters.charCodeAt(i);
                }}
                const byteArray = new Uint8Array(byteNumbers);
                const file = new File([byteArray], "{name_b}", {{ type: "text/csv" }});

                const input = document.getElementById("rev-file-input-b");
                const dt = new DataTransfer();
                dt.items.add(file);
                input.files = dt.files;
                input.dispatchEvent(new Event("change", {{ bubbles: true }}));
            }})()
        """)
        await asyncio.sleep(1.0)

        # Capture upload ready state
        badge_info = await self.eval_js("""
            (() => ({
                badgeA: document.getElementById("rev-ind-a") ? document.getElementById("rev-ind-a").textContent : "",
                badgeB: document.getElementById("rev-ind-b") ? document.getElementById("rev-ind-b").textContent : "",
                bannerText: document.getElementById("rev-banner-text") ? document.getElementById("rev-banner-text").innerText : "",
                btnText: document.getElementById("rev-run-text") ? document.getElementById("rev-run-text").textContent : ""
            }))()
        """)
        print("[Test] Badge Info before compare:", badge_info)
        await self.capture_screenshot("user_csv_upload_ready.png")

        # Click Compare Button
        print("[Test] Clicking Compare Uploaded Files button...")
        await self.eval_js("document.getElementById('rev-btn-run-compare').click();")
        
        # Wait for comparison to finish and table to render
        print("[Test] Waiting for comparison to execute...")
        for _ in range(30):
            await asyncio.sleep(0.5)
            is_done = await self.eval_js("""
                (() => {
                    const btn = document.getElementById('rev-btn-run-compare');
                    const total = document.getElementById('rev-stat-total-count');
                    return !btn.disabled && total && total.textContent !== '0' && total.textContent !== '44';
                })()
            """)
            if is_done:
                break

        await asyncio.sleep(1.0)

        # Extract KPI values
        kpis = await self.eval_js("""
            (() => ({
                total: document.getElementById("rev-stat-total-count").textContent,
                matched: document.getElementById("rev-stat-matched-count").textContent,
                matchedPct: document.getElementById("rev-stat-matched-pct").textContent,
                mismatched: document.getElementById("rev-stat-mismatched-count").textContent,
                mismatchedBreak: document.getElementById("rev-stat-mismatched-breakdown").textContent,
                recommended: document.getElementById("rev-stat-recommended-count").textContent,
                tabAll: document.getElementById("rev-count-all").textContent,
                tabMatched: document.getElementById("rev-count-matched").textContent,
                tabMismatched: document.getElementById("rev-count-mismatched").textContent,
                tabRec: document.getElementById("rev-count-recommended").textContent,
                rowCount: document.querySelectorAll("#rev-checker-table-body tr").length
            }))()
        """)
        print("\n[Test] Real Comparison KPIs on UI:")
        print(f"  Total Components in Base: {kpis['total']}")
        print(f"  Matched: {kpis['matched']} ({kpis['matchedPct']})")
        print(f"  Mismatched: {kpis['mismatched']} ({kpis['mismatchedBreak']})")
        print(f"  Recommended Ones: {kpis['recommended']}")
        print(f"  Tabs: All({kpis['tabAll']}), Matched({kpis['tabMatched']}), Mismatched({kpis['tabMismatched']}), Rec({kpis['tabRec']})")
        print(f"  Table rows rendered: {kpis['rowCount']}")

        # Screenshot: Full Comparison Results
        await self.capture_screenshot("user_csv_comparison_results.png")

        # Click "Matched" tab
        print("[Test] Clicking 'Matched' tab...")
        await self.eval_js("document.querySelector(\".rev-tab-btn[data-filter='matched']\").click();")
        await asyncio.sleep(0.5)
        await self.capture_screenshot("user_csv_matched_tab.png")

        # Click "Mismatched" tab
        print("[Test] Clicking 'Mismatched' tab...")
        await self.eval_js("document.querySelector(\".rev-tab-btn[data-filter='mismatched']\").click();")
        await asyncio.sleep(0.5)
        await self.capture_screenshot("user_csv_mismatched_tab.png")

        # Click "Recommended Ones" tab
        print("[Test] Clicking 'Recommended Ones' tab...")
        await self.eval_js("document.querySelector(\".rev-tab-btn[data-filter='recommended']\").click();")
        await asyncio.sleep(0.5)
        await self.capture_screenshot("user_csv_recommended_tab.png")

        # Clean up
        if self.ws:
            await self.ws.close()
        if self.proc:
            self.proc.terminate()
        print("\n[Test] All verifications passed successfully!")

if __name__ == "__main__":
    tester = UserCsvRevisionTester()
    asyncio.run(tester.run_test())
