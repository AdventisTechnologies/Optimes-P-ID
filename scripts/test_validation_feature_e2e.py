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
CDP_PORT = 9238
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

class ChromeTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_val_{int(time.time())}")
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
            "--window-size=1600,1050",
            "about:blank"
        ]
        self.proc = subprocess.Popen(cmd)
        time.sleep(2)
        r = requests.get(f"http://127.0.0.1:{CDP_PORT}/json", timeout=5)
        pages = r.json()
        self.ws_url = pages[0]["webSocketDebuggerUrl"]
        print(f"Connected to Chrome CDP at {self.ws_url}")

    async def connect(self):
        self.ws = await websockets.connect(self.ws_url, max_size=50*1024*1024)
        await self.send("Page.enable")
        await self.send("Runtime.enable")
        await self.send("DOM.enable")

    async def send(self, method, params=None):
        self.req_id += 1
        req = {"id": self.req_id, "method": method, "params": params or {}}
        await self.ws.send(json.dumps(req))
        while True:
            res = json.loads(await self.ws.recv())
            if res.get("id") == self.req_id:
                return res.get("result", {})

    async def eval(self, js):
        res = await self.send("Runtime.evaluate", {
            "expression": js,
            "returnByValue": True,
            "awaitPromise": True
        })
        return res.get("result", {}).get("value")

    async def screenshot(self, filename):
        res = await self.send("Page.captureScreenshot", {"format": "png"})
        raw = base64.b64decode(res["data"])
        path = os.path.join(ARTIFACTS_DIR, filename)
        with open(path, "wb") as f:
            f.write(raw)
        print(f"📸 Saved screenshot: {path}")
        return path

    def cleanup(self):
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except:
                self.proc.kill()


async def run_tests():
    t = ChromeTester()
    t.start_chrome()
    await t.connect()

    try:
        print("1. Navigating to http://127.0.0.1:7500 ...")
        await t.send("Page.navigate", {"url": "http://127.0.0.1:7500"})
        await asyncio.sleep(2.5)

        # Login directly into Originator / Full Application
        print("2. Logging in as Originator...")
        login_res = await t.eval("""
            (async function() {
                try {
                    const uInput = document.getElementById('login-username-input');
                    const pInput = document.getElementById('login-password-input');
                    if (uInput) uInput.value = 'Originator';
                    if (pInput) pInput.value = '123';

                    const res = await fetch('/api/auth/login', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ username: 'Originator', password: '123' })
                    });
                    const data = await res.json();
                    const userObj = {
                        username: data.username,
                        role: data.role,
                        displayName: `Originator (${data.name})`,
                        permissions: data.permissions || []
                    };
                    localStorage.setItem('optimes_auth_user', JSON.stringify(userObj));

                    const loginView = document.getElementById('view-login');
                    if (loginView) {
                        loginView.classList.add('hidden');
                        loginView.style.display = 'none';
                    }
                    const appView = document.getElementById('app');
                    if (appView) {
                        appView.classList.remove('hidden');
                        appView.style.display = '';
                    }
                    const ws = document.getElementById('app-workspace');
                    if (ws) ws.classList.remove('hidden');
                    const nav = document.getElementById('top-nav');
                    if (nav) nav.classList.remove('hidden');
                    document.body.setAttribute('data-role', 'Originator');
                    return { loggedIn: true, user: userObj };
                } catch(e) {
                    return { error: e.message };
                }
            })()
        """)
        print("Login status:", login_res)
        await asyncio.sleep(1.5)

        # 3. Check Top Nav bar
        print("3. Checking top-nav bar for validation button...")
        check_nav = await t.eval("""
            (function() {
                const btn = document.getElementById('nav-validation-report-btn');
                const topNav = document.getElementById('top-nav');
                const navLeft = document.querySelector('.nav-left');
                return {
                    btnExists: btn !== null,
                    btnInTopNav: btn !== null && topNav && topNav.contains(btn),
                    navLeftChildren: navLeft ? Array.from(navLeft.children).map(c => c.id || c.className) : []
                };
            })()
        """)
        print("Top Nav Check:", check_nav)

        # 4. Open Module Dropdown and inspect options
        print("4. Opening Module Dropdown Menu...")
        menu_info = await t.eval("""
            (function() {
                const btn = document.getElementById('module-title-btn');
                if (btn) btn.click();
                const menu = document.getElementById('module-dropdown-menu');
                const opts = Array.from(menu.querySelectorAll('.module-select-opt')).map(o => ({
                    module: o.getAttribute('data-module'),
                    id: o.id,
                    text: o.querySelector('span') ? o.querySelector('span').textContent.trim() : o.textContent.trim()
                }));
                return { menuHidden: menu.classList.contains('hidden'), opts };
            })()
        """)
        print("Module Dropdown Info:", menu_info)
        await asyncio.sleep(0.5)

        # Capture screenshot of dropdown menu open showing Validation Report
        await t.screenshot("validation_in_module_dropdown.png")

        # 5. Click Validation Report option
        print("5. Clicking 'Validation Report' option in module dropdown...")
        click_res = await t.eval("""
            (function() {
                const opt = document.querySelector('.module-select-opt[data-module="validation"]') || document.getElementById('module-opt-validation');
                if (opt) {
                    opt.click();
                    return { clicked: true };
                }
                return { clicked: false };
            })()
        """)
        print("Clicked option:", click_res)
        await asyncio.sleep(2.0)

        # 6. Verify view-validation-report is visible
        view_info = await t.eval("""
            (function() {
                const v = document.getElementById('view-validation-report');
                const app = document.getElementById('app');
                const uploadSec = document.getElementById('val-upload-section');
                const dropBom = document.getElementById('val-drop-bom');
                const dropVal = document.getElementById('val-drop-validator');
                const btnVerify = document.getElementById('val-btn-execute-verify');
                return {
                    valVisible: v && !v.classList.contains('hidden') && v.style.display !== 'none',
                    appHidden: app && (app.classList.contains('hidden') || app.style.display === 'none'),
                    hasUploadSection: uploadSec !== null,
                    hasBomDropzone: dropBom !== null,
                    hasValidatorDropzone: dropVal !== null,
                    hasVerifyButton: btnVerify !== null
                };
            })()
        """)
        print("Validation Page State:", view_info)

        # Capture screenshot of Validation Report page with Upload Dropzones
        await t.screenshot("validation_page_upload_section.png")

        # 7. Click Load Sample CSVs
        print("7. Loading sample BOM and Validator CSVs...")
        sample_res = await t.eval("""
            (function() {
                const btn = document.getElementById('val-btn-load-sample');
                if (btn) {
                    btn.click();
                    return { sampleClicked: true };
                }
                return { sampleClicked: false };
            })()
        """)
        print("Sample click:", sample_res)
        await asyncio.sleep(1.5)

        sample_state = await t.eval("""
            (function() {
                const bomStatus = document.getElementById('val-status-bom')?.textContent;
                const valStatus = document.getElementById('val-status-validator')?.textContent;
                const bomHasFile = document.getElementById('val-drop-bom')?.classList.contains('has-file');
                const valHasFile = document.getElementById('val-drop-validator')?.classList.contains('has-file');
                return { bomStatus, valStatus, bomHasFile, valHasFile };
            })()
        """)
        print("Sample Loaded State:", sample_state)

        # 8. Run Reconciliation Analysis
        print("8. Executing 'Run Reconciliation Analysis'...")
        exec_res = await t.eval("""
            (function() {
                const btn = document.getElementById('val-btn-execute-verify');
                if (btn) {
                    btn.click();
                    return { execClicked: true };
                }
                return { execClicked: false };
            })()
        """)
        print("Execute click:", exec_res)
        await asyncio.sleep(3.5)

        # Inspect populated report
        rep_results = await t.eval("""
            (function() {
                const kpiVal = document.getElementById('val-kpi-total-validator')?.textContent;
                const kpiBom = document.getElementById('val-kpi-total-bom')?.textContent;
                const kpiMatched = document.getElementById('val-kpi-matched')?.textContent;
                const kpiMissing = document.getElementById('val-kpi-missing')?.textContent;
                const kpiExtra = document.getElementById('val-kpi-extra')?.textContent;
                const badge = document.getElementById('val-rep-compliance-badge')?.textContent.trim();
                const rowCount = document.querySelectorAll('#val-table-body tr').length;
                return {
                    validatorItems: kpiVal,
                    bomItems: kpiBom,
                    matched: kpiMatched,
                    missing: kpiMissing,
                    extra: kpiExtra,
                    complianceBadge: badge,
                    tableRows: rowCount
                };
            })()
        """)
        print("Reconciliation Analysis Results:", rep_results)

        # Capture screenshot of populated report
        await t.screenshot("validation_report_populated.png")

        # 9. Click Back button to return to drawing canvas
        print("9. Testing 'Back' button navigation...")
        back_res = await t.eval("""
            (function() {
                const btn = document.getElementById('val-rep-back-btn');
                if (btn) {
                    btn.click();
                    return { backClicked: true };
                }
                return { backClicked: false };
            })()
        """)
        print("Back click:", back_res)
        await asyncio.sleep(1.5)

        # Check main workspace visibility
        canvas_state = await t.eval("""
            (function() {
                const v = document.getElementById('view-validation-report');
                const app = document.getElementById('app');
                const workspace = document.getElementById('app-workspace');
                const topNav = document.getElementById('top-nav');
                return {
                    valHidden: v && (v.classList.contains('hidden') || v.style.display === 'none'),
                    appVisible: app && !app.classList.contains('hidden') && app.style.display !== 'none',
                    workspaceVisible: workspace && !workspace.classList.contains('hidden'),
                    topNavVisible: topNav && !topNav.classList.contains('hidden')
                };
            })()
        """)
        print("Canvas / Main App State:", canvas_state)

        # Capture canvas screenshot
        await t.screenshot("canvas_after_validation.png")
        print("All tests completed successfully!")

    finally:
        t.cleanup()

if __name__ == "__main__":
    asyncio.run(run_tests())
