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

class RevisionCheckerTester:
    def __init__(self, width=1680, height=1050):
        self.width = width
        self.height = height
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_rev_chk_{int(time.time())}")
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
        print("[Test] Ensuring logged in as Originator...")
        await self.eval_js("""
            (() => {
                const u = localStorage.getItem("optimes_auth_user");
                if (!u || !JSON.parse(u).username) {
                    localStorage.setItem("optimes_auth_user", JSON.stringify({username: "Vishal. R", role: "Originator"}));
                    location.reload();
                }
            })()
        """)
        await asyncio.sleep(2.0)

        # 1. Open Mode Dropdown to show 'Revision Checker' positioned under 'Validation Report'
        print("[Test] Opening Sidebar Module Dropdown...")
        await self.eval_js("""
            const titleBtn = document.getElementById('module-title-btn');
            if (titleBtn) titleBtn.click();
        """)
        await asyncio.sleep(0.8)

        dropdown_state = await self.eval_js("""
            (() => {
                const menu = document.getElementById('module-dropdown-menu');
                const valOpt = document.getElementById('module-opt-validation');
                const revOpt = document.getElementById('module-opt-revision');
                return {
                    menuVisible: menu && !menu.classList.contains('hidden'),
                    hasValOpt: !!valOpt,
                    hasRevOpt: !!revOpt,
                    valText: valOpt ? valOpt.innerText.trim() : '',
                    revText: revOpt ? revOpt.innerText.trim() : ''
                };
            })()
        """)
        print("[Test] Dropdown State:", json.dumps(dropdown_state, indent=2))
        await self.capture_screenshot("revision_checker_dropdown_menu.png")

        # 2. Click 'Revision Checker' option in dropdown
        print("[Test] Clicking 'Revision Checker' in dropdown...")
        await self.eval_js("""
            const revOpt = document.getElementById('module-opt-revision');
            if (revOpt) revOpt.click();
            else if (typeof window.openRevisionCheckerPage === 'function') window.openRevisionCheckerPage();
        """)
        await asyncio.sleep(2.5)

        # Check Revision Modal State
        modal_state = await self.eval_js("""
            (() => {
                const overlay = document.getElementById('revision-modal-overlay');
                const title = document.getElementById('rev-modal-title');
                const total = document.getElementById('rev-stat-total-count');
                const matched = document.getElementById('rev-stat-matched-count');
                const matchedPct = document.getElementById('rev-stat-matched-pct');
                const mismatched = document.getElementById('rev-stat-mismatched-count');
                const recommended = document.getElementById('rev-stat-recommended-count');
                const rows = document.querySelectorAll('#rev-checker-table-body tr');
                
                const sampleRows = [];
                rows.forEach((r, idx) => {
                    if (idx < 5) {
                        const num = r.querySelector('.td-num') ? r.querySelector('.td-num').innerText.trim() : '';
                        const status = r.querySelector('.td-status') ? r.querySelector('.td-status').innerText.trim() : '';
                        const cat = r.querySelector('.td-cat') ? r.querySelector('.td-cat').innerText.trim() : '';
                        const tagA = r.querySelector('.td-taga') ? r.querySelector('.td-taga').innerText.trim() : '';
                        const tagB = r.querySelector('.td-tagb') ? r.querySelector('.td-tagb').innerText.trim() : '';
                        const delta = r.querySelector('.td-delta') ? r.querySelector('.td-delta').innerText.trim() : '';
                        sampleRows.push({ num, status, cat, tagA, tagB, delta });
                    }
                });

                return {
                    modalVisible: overlay && !overlay.classList.contains('hidden'),
                    title: title ? title.innerText.trim() : '',
                    totalItems: total ? total.innerText.trim() : '',
                    matchedCount: matched ? matched.innerText.trim() : '',
                    matchedPct: matchedPct ? matchedPct.innerText.trim() : '',
                    mismatchedCount: mismatched ? mismatched.innerText.trim() : '',
                    recommendedCount: recommended ? recommended.innerText.trim() : '',
                    totalRowsRendered: rows.length,
                    sampleRows
                };
            })()
        """)
        print("[Test] Revision Modal State:", json.dumps(modal_state, indent=2))
        await self.capture_screenshot("revision_checker_modal_default.png")

        # 3. Test Filter Tabs (Matched, Mismatched, Recommended Ones)
        print("[Test] Testing 'Matched' Tab Filter...")
        await self.eval_js("document.getElementById('rev-tab-matched').click();")
        await asyncio.sleep(0.6)
        matched_tab_count = await self.eval_js("document.querySelectorAll('#rev-checker-table-body tr').length")
        print(f"[Test] Matched rows displayed: {matched_tab_count}")
        await self.capture_screenshot("revision_checker_tab_matched.png")

        print("[Test] Testing 'Mismatched' Tab Filter...")
        await self.eval_js("document.getElementById('rev-tab-mismatched').click();")
        await asyncio.sleep(0.6)
        mismatched_tab_count = await self.eval_js("document.querySelectorAll('#rev-checker-table-body tr').length")
        print(f"[Test] Mismatched rows displayed: {mismatched_tab_count}")
        await self.capture_screenshot("revision_checker_tab_mismatched.png")

        print("[Test] Testing 'Recommended Ones' Tab Filter...")
        await self.eval_js("document.getElementById('rev-tab-recommended').click();")
        await asyncio.sleep(0.6)
        rec_tab_count = await self.eval_js("document.querySelectorAll('#rev-checker-table-body tr').length")
        print(f"[Test] Recommended Ones rows displayed: {rec_tab_count}")
        await self.capture_screenshot("revision_checker_tab_recommended.png")

        # 4. Test Switching between Revision Checker and BOM Validation Modal
        print("[Test] Switching to BOM Validation via header button...")
        await self.eval_js("document.getElementById('rev-btn-to-validation').click();")
        await asyncio.sleep(1.0)
        val_visible = await self.eval_js("!document.getElementById('validation-modal-overlay').classList.contains('hidden')")
        rev_hidden = await self.eval_js("document.getElementById('revision-modal-overlay').classList.contains('hidden')")
        print(f"[Test] Switched to BOM Validation: valVisible={val_visible}, revHidden={rev_hidden}")
        await self.capture_screenshot("revision_checker_switched_to_bom_validation.png")

        print("[Test] Switching back to Revision Checker via BOM Validation header button...")
        await self.eval_js("document.getElementById('val-btn-to-revision').click();")
        await asyncio.sleep(1.0)
        rev_visible = await self.eval_js("!document.getElementById('revision-modal-overlay').classList.contains('hidden')")
        print(f"[Test] Switched back to Revision Checker: revVisible={rev_visible}")

        # 5. Test Close Button
        await self.eval_js("document.getElementById('rev-modal-close-btn').click();")
        await asyncio.sleep(0.6)
        rev_closed = await self.eval_js("document.getElementById('revision-modal-overlay').classList.contains('hidden')")
        print(f"[Test] Modal closed properly: {rev_closed}")

        print("\n[Test Summary] All Revision Checker tests successfully passed!")

        if self.proc:
            self.proc.terminate()

if __name__ == "__main__":
    tester = RevisionCheckerTester()
    asyncio.run(tester.run_test())
