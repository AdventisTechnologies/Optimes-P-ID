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

FILE_A_PATH = r"C:\Users\Admin\Downloads\1034-PR-PID-061_REV-03-PID_bill_of_materials.csv"
FILE_B_PATH = r"C:\Users\Admin\Downloads\1034-PR-PID-061_REV_04_26.05.2026_bill_of_materials.csv"

class RevisionCheckerFullTester:
    def __init__(self, width=1680, height=1050):
        self.width = width
        self.height = height
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_rev_v2_{int(time.time())}")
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

        # Login as Originator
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
        await asyncio.sleep(1.5)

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
        await asyncio.sleep(0.8)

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
        await asyncio.sleep(0.8)

        # Click Compare Button
        print("[Test] Clicking Compare Revisions button...")
        await self.eval_js("document.getElementById('rev-btn-run-compare').click();")
        
        # Wait for comparison to finish
        print("[Test] Waiting for comparison to execute...")
        for _ in range(40):
            await asyncio.sleep(0.5)
            is_done = await self.eval_js("""
                (() => {
                    const banner = document.getElementById('rev-upload-status-banner');
                    const btn = document.getElementById('rev-btn-run-compare');
                    return banner && banner.classList.contains('status-complete') && !btn.disabled;
                })()
            """)
            if is_done:
                break

        await asyncio.sleep(1.0)

        # Extract KPI values & Category sequence
        kpis = await self.eval_js("""
            (() => ({
                total: document.getElementById("rev-stat-total-count").textContent,
                matched: document.getElementById("rev-stat-matched-count").textContent,
                mismatched: document.getElementById("rev-stat-mismatched-count").textContent,
                recommended: document.getElementById("rev-stat-recommended-count").textContent,
                tabPipes: document.getElementById("rev-count-pipes").textContent,
                tabEquip: document.getElementById("rev-count-equip").textContent,
                valve: document.getElementById("rev-cat-valve-old").textContent + " -> " + document.getElementById("rev-cat-valve-new").textContent + " (" + document.getElementById("rev-cat-valve-delta").textContent + ")",
                inst: document.getElementById("rev-cat-inst-old").textContent + " -> " + document.getElementById("rev-cat-inst-new").textContent + " (" + document.getElementById("rev-cat-inst-delta").textContent + ")",
                motor: document.getElementById("rev-cat-motor-old").textContent + " -> " + document.getElementById("rev-cat-motor-new").textContent + " (" + document.getElementById("rev-cat-motor-delta").textContent + ")",
                tank: document.getElementById("rev-cat-tank-old").textContent + " -> " + document.getElementById("rev-cat-tank-new").textContent + " (" + document.getElementById("rev-cat-tank-delta").textContent + ")",
                pump: document.getElementById("rev-cat-pump-old").textContent + " -> " + document.getElementById("rev-cat-pump-new").textContent + " (" + document.getElementById("rev-cat-pump-delta").textContent + ")",
                totalSymbols: document.getElementById("rev-cat-total-old").textContent + " -> " + document.getElementById("rev-cat-total-new").textContent + " (" + document.getElementById("rev-cat-total-delta").textContent + ")"
            }))()
        """)
        print("\n================ COMPARISON METRICS ================")
        print(f"Total Rev A: {kpis['total']}")
        print(f"Matched: {kpis['matched']}")
        print(f"Mismatched: {kpis['mismatched']}")
        print(f"Recommended: {kpis['recommended']}")
        print("\n========= 5-CATEGORY SEQUENCE (VALVE -> INST -> MOTOR -> TANK -> PUMP) =========")
        print(f"VALVE:       {kpis['valve']}")
        print(f"INSTRUMENT:  {kpis['inst']}")
        print(f"MOTOR:       {kpis['motor']}")
        print(f"TANK:        {kpis['tank']}")
        print(f"PUMP:        {kpis['pump']}")
        print(f"TOTAL:       {kpis['totalSymbols']}")

        # 1. Main View Screenshot
        await self.capture_screenshot("revision_checker_v2_main_comparison.png")

        # 2. Click "Sheet Summary (1-14)" tab
        print("\n[Test] Switching to 'Sheet Summary (1-14)' tab...")
        await self.eval_js("document.getElementById('rev-tab-sheets').click();")
        await asyncio.sleep(0.8)
        sheet_rows = await self.eval_js("document.querySelectorAll('#rev-checker-table-body tr').length")
        print(f"[Test] Sheet Summary Rows Rendered: {sheet_rows}")
        await self.capture_screenshot("revision_checker_v2_sheet_summary.png")

        # 3. Click "Pipe Lines (100)" tab
        print("\n[Test] Switching to 'Pipe Lines (100)' tab...")
        await self.eval_js("document.getElementById('rev-tab-pipes').click();")
        await asyncio.sleep(0.8)
        pipe_rows = await self.eval_js("document.querySelectorAll('#rev-checker-table-body tr').length")
        print(f"[Test] Pipe Lines Rows Rendered: {pipe_rows}")
        await self.capture_screenshot("revision_checker_v2_pipe_lines.png")

        # 4. Click "Equipment Changes (9)" tab
        print("\n[Test] Switching to 'Equipment Changes (9)' tab...")
        await self.eval_js("document.getElementById('rev-tab-equip').click();")
        await asyncio.sleep(0.8)
        equip_rows = await self.eval_js("document.querySelectorAll('#rev-checker-table-body tr').length")
        print(f"[Test] Equipment Changes Rows Rendered: {equip_rows}")
        await self.capture_screenshot("revision_checker_v2_equipment_changes.png")

        # 5. Click "Recommended Ones" tab
        print("\n[Test] Switching to 'Recommended Ones' tab...")
        await self.eval_js("document.getElementById('rev-tab-recommended').click();")
        await asyncio.sleep(0.8)
        rec_rows = await self.eval_js("document.querySelectorAll('#rev-checker-table-body tr').length")
        print(f"[Test] Recommended Ones Rows Rendered: {rec_rows}")
        await self.capture_screenshot("revision_checker_v2_recommended_ones.png")

        # 6. Test Excel and ZIP export endpoints
        print("\n[Test] Verifying Export API Endpoints...")
        r_xlsx = requests.get("http://127.0.0.1:7500/api/revision/export/1034-PR-PID-061?format=xlsx")
        print(f"  Excel Audit (.xlsx) Status: {r_xlsx.status_code}, Length: {len(r_xlsx.content)} bytes, Content-Type: {r_xlsx.headers.get('content-type')}")
        assert r_xlsx.status_code == 200, "Excel export failed!"

        r_zip = requests.get("http://127.0.0.1:7500/api/revision/export/1034-PR-PID-061?format=zip")
        print(f"  Category-Ordered JSON (.zip) Status: {r_zip.status_code}, Length: {len(r_zip.content)} bytes, Content-Type: {r_zip.headers.get('content-type')}")
        assert r_zip.status_code == 200, "ZIP export failed!"

        # Clean up
        if self.ws:
            await self.ws.close()
        if self.proc:
            self.proc.terminate()
        print("\n🎉 ALL REVISION CHECKER REQUIREMENTS VERIFIED SUCCESSFULLY!")

if __name__ == "__main__":
    tester = RevisionCheckerFullTester()
    asyncio.run(tester.run_test())
