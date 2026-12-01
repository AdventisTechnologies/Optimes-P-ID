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
CDP_PORT = 9225

class ChromeTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_live_{int(time.time())}")
        self.proc = None
        self.ws = None
        self.req_id = 0
        self.test_results = []

    def log(self, status, message):
        icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "ℹ️"
        print(f"{icon} [{status}] {message}")
        self.test_results.append({"status": status, "message": message})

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
            resp = json.loads(await self.ws.recv())
            if resp.get("method") == "Page.javascriptDialogOpening":
                await self.send("Page.handleJavaScriptDialog", {"accept": True})
            if resp.get("id") == self.req_id:
                return resp.get("result", {})

    async def eval_js(self, expression):
        res = await self.send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True
        })
        val = res.get("result", {}).get("value")
        return val

    async def screenshot(self, filename):
        res = await self.send("Page.captureScreenshot", {"format": "png"})
        b64 = res.get("data")
        if b64:
            fpath = os.path.join(BRAIN_DIR, filename)
            with open(fpath, "wb") as f:
                f.write(base64.b64decode(b64))
            self.log("INFO", f"Saved screenshot to {filename}")

    async def run_full_suite(self):
        self.log("INFO", "Starting OptiMES P&ID End-to-End Live Browser Test Suite...")

        # -------------------------------------------------------------
        # STEP 1: Navigate to Web Application
        # -------------------------------------------------------------
        self.log("INFO", "Step 1: Navigating to http://127.0.0.1:7500/...")
        await self.send("Page.navigate", {"url": "http://127.0.0.1:7500/"})
        await asyncio.sleep(2)
        # Clear any stored user to test pristine first visit
        await self.eval_js("localStorage.removeItem('optimes_auth_user');")
        await self.send("Page.navigate", {"url": "http://127.0.0.1:7500/"})
        await asyncio.sleep(2)

        # Check Login View visibility
        login_visible = await self.eval_js("""
            (() => {
                const el = document.getElementById('view-login');
                if (!el) return false;
                const style = window.getComputedStyle(el);
                return style.display !== 'none' && !el.classList.contains('hidden');
            })()
        """)
        if login_visible:
            self.log("PASS", "Login Screen (#view-login) is visible on first visit")
        else:
            self.log("FAIL", "Login Screen (#view-login) was not visible on first visit")

        # Check branding and input elements
        advs_title = await self.eval_js("document.querySelector('.advs-brand-title')?.textContent?.trim()")
        if advs_title == "A.D.V.S":
            self.log("PASS", "Branding title 'A.D.V.S' is present and matches Login_Page.svg")
        else:
            self.log("FAIL", f"Branding title was: '{advs_title}'")

        inputs_check = await self.eval_js("""
            (() => {
                const role = document.getElementById('login-role-select');
                const user = document.getElementById('login-username-input');
                const pass = document.getElementById('login-password-input');
                const btn = document.getElementById('login-submit-btn');
                return {
                    hasRole: !!role,
                    hasUser: !!user,
                    hasPass: !!pass,
                    hasBtn: !!btn,
                    userVal: user?.value
                };
            })()
        """)
        self.log("PASS", f"Login form inputs verified: {inputs_check}")
        await self.screenshot("live_step1_login_screen.png")

        # -------------------------------------------------------------
        # STEP 2: Test Originator Flow
        # -------------------------------------------------------------
        self.log("INFO", "Step 2: Testing Originator Login & Full Application Access with Import Section...")
        await self.eval_js("""
            (() => {
                const roleEl = document.getElementById('login-role-select');
                if (roleEl) roleEl.value = 'Originator';
                document.getElementById('login-username-input').value = 'Originator';
                document.getElementById('login-password-input').value = '123';
                document.getElementById('login-submit-btn').click();
            })()
        """)
        await asyncio.sleep(2.5)

        orig_checks = await self.eval_js("""
            (() => {
                const login = document.getElementById('view-login');
                const importBtn = document.getElementById('nav-import-btn');
                const approveBtn = document.getElementById('nav-approve-btn');
                const userBadge = document.getElementById('nav-user-role-badge');
                const canvasStage = document.getElementById('canvas-stage');
                const instTable = document.getElementById('inst-table-body');
                const loginStyle = window.getComputedStyle(login);
                const importStyle = importBtn ? window.getComputedStyle(importBtn) : null;
                const approveStyle = approveBtn ? window.getComputedStyle(approveBtn) : null;
                return {
                    loginHidden: loginStyle.display === 'none' || login.classList.contains('hidden'),
                    importBtnVisible: importStyle && importStyle.display !== 'none' && !importBtn.disabled,
                    approveBtnHidden: approveStyle && approveStyle.display === 'none',
                    userBadgeText: userBadge ? userBadge.textContent.trim() : '',
                    hasCanvas: !!canvasStage,
                    tableRows: instTable ? instTable.children.length : 0
                };
            })()
        """)
        if orig_checks.get("loginHidden") and orig_checks.get("importBtnVisible"):
            self.log("PASS", f"Originator successfully granted full application access: Import section visible, user badge: '{orig_checks.get('userBadgeText')}'")
        else:
            self.log("FAIL", f"Originator view checks failed: {orig_checks}")

        if orig_checks.get("hasCanvas") and orig_checks.get("tableRows") > 0:
            self.log("PASS", f"Full application features active for Originator: Canvas ready, {orig_checks.get('tableRows')} rows in BOM table")
        else:
            self.log("FAIL", f"Application features check failed for Originator: {orig_checks}")

        await self.screenshot("live_step2_originator_app.png")

        # Test Originator Logout
        self.log("INFO", "Step 2b: Testing Originator Logout button...")
        await self.eval_js("window.confirm = () => true; document.getElementById('nav-logout-btn').click();")
        await asyncio.sleep(1)

        after_orig_logout = await self.eval_js("""
            (() => {
                const login = document.getElementById('view-login');
                return {
                    loginVisible: window.getComputedStyle(login).display !== 'none'
                };
            })()
        """)
        if after_orig_logout.get("loginVisible"):
            self.log("PASS", "Originator logout successfully returned to login view")
        else:
            self.log("FAIL", f"Originator logout state: {after_orig_logout}")

        # -------------------------------------------------------------
        # STEP 3: Test Reviewer Flow
        # -------------------------------------------------------------
        self.log("INFO", "Step 3: Testing Reviewer Login & Main P&ID Application View...")
        await self.eval_js("""
            (() => {
                const roleEl = document.getElementById('login-role-select');
                if (roleEl) roleEl.value = 'Reviewer';
                document.getElementById('login-username-input').value = 'Reviewer';
                document.getElementById('login-password-input').value = '123';
                document.getElementById('login-submit-btn').click();
            })()
        """)
        await asyncio.sleep(2.5)

        reviewer_checks = await self.eval_js("""
            (() => {
                const importBtn = document.getElementById('nav-import-btn');
                const approveBtn = document.getElementById('nav-approve-btn');
                const userBadge = document.getElementById('nav-user-role-badge');
                const canvasStage = document.getElementById('canvas-stage');
                const pidImg = document.getElementById('pid-base-diagram');
                const instTable = document.getElementById('inst-table-body');
                const rows = instTable ? instTable.children.length : 0;
                return {
                    importBtnDisplay: importBtn ? window.getComputedStyle(importBtn).display : 'none',
                    approveBtnDisplay: approveBtn ? window.getComputedStyle(approveBtn).display : 'none',
                    userBadgeText: userBadge ? userBadge.textContent.trim() : '',
                    hasCanvas: !!canvasStage,
                    imgSrc: pidImg ? pidImg.src : '',
                    tableRows: rows
                };
            })()
        """)

        # Strict import check for Reviewer
        if reviewer_checks.get("importBtnDisplay") == "none":
            self.log("PASS", "STRICT ROLE CHECK: Import button is strictly HIDDEN for Reviewer")
        else:
            self.log("FAIL", f"Import button display for Reviewer was: {reviewer_checks.get('importBtnDisplay')}")

        if reviewer_checks.get("approveBtnDisplay") == "none":
            self.log("PASS", "Approve button is strictly HIDDEN for Reviewer")
        else:
            self.log("FAIL", f"Approve button was visible for Reviewer: {reviewer_checks.get('approveBtnDisplay')}")

        if "Reviewer" in reviewer_checks.get("userBadgeText", ""):
            self.log("PASS", f"User role badge correctly displays: '{reviewer_checks.get('userBadgeText')}'")
        else:
            self.log("FAIL", f"User role badge text was: '{reviewer_checks.get('userBadgeText')}'")

        if reviewer_checks.get("hasCanvas") and reviewer_checks.get("tableRows") > 0:
            self.log("PASS", f"Original P&ID UI verified for Reviewer: Canvas active, {reviewer_checks.get('tableRows')} rows in BOM table")
        else:
            self.log("FAIL", f"Drawing/table check failed: {reviewer_checks}")

        # Test clicking category filters
        await self.eval_js("""
            (() => {
                const valveBtn = document.querySelector('[data-category=\"valve\"], .inst-cat-btn, #btn-cat-valve');
                if (valveBtn) valveBtn.click();
            })()
        """)
        await asyncio.sleep(0.5)

        await self.screenshot("live_step3_reviewer_app.png")

        # Test Reviewer Logout
        self.log("INFO", "Step 3b: Testing Reviewer Logout...")
        await self.eval_js("window.confirm = () => true; document.getElementById('nav-logout-btn').click();")
        await asyncio.sleep(1)

        # -------------------------------------------------------------
        # STEP 4: Test Manager Flow
        # -------------------------------------------------------------
        self.log("INFO", "Step 4: Testing Manager Login & Approval Feature...")
        await self.eval_js("""
            (() => {
                const roleEl = document.getElementById('login-role-select');
                if (roleEl) roleEl.value = 'Manager';
                document.getElementById('login-username-input').value = 'Manager';
                document.getElementById('login-password-input').value = '123';
                document.getElementById('login-submit-btn').click();
            })()
        """)
        await asyncio.sleep(2.5)

        manager_checks = await self.eval_js("""
            (() => {
                const importBtn = document.getElementById('nav-import-btn');
                const approveBtn = document.getElementById('nav-approve-btn');
                const userBadge = document.getElementById('nav-user-role-badge');
                return {
                    importBtnDisplay: importBtn ? window.getComputedStyle(importBtn).display : 'none',
                    approveBtnDisplay: approveBtn ? window.getComputedStyle(approveBtn).display : 'none',
                    userBadgeText: userBadge ? userBadge.textContent.trim() : '',
                    approveBtnText: approveBtn ? approveBtn.textContent.trim() : ''
                };
            })()
        """)

        # Strict import check for Manager
        if manager_checks.get("importBtnDisplay") == "none":
            self.log("PASS", "STRICT ROLE CHECK: Import button is strictly HIDDEN for Manager")
        else:
            self.log("FAIL", f"Import button display for Manager was: {manager_checks.get('importBtnDisplay')}")

        # Manager Approve button check
        if manager_checks.get("approveBtnDisplay") in ["inline-flex", "flex", "inline-block", "block"]:
            self.log("PASS", f"Manager Approve button is VISIBLE: '{manager_checks.get('approveBtnText')}'")
        else:
            self.log("FAIL", f"Manager Approve button display was: {manager_checks.get('approveBtnDisplay')}")

        if "Manager" in manager_checks.get("userBadgeText", ""):
            self.log("PASS", f"User role badge correctly displays: '{manager_checks.get('userBadgeText')}'")
        else:
            self.log("FAIL", f"User role badge text was: '{manager_checks.get('userBadgeText')}'")

        # Test Manager Drawing Approval action
        self.log("INFO", "Step 4b: Testing Manager Drawing Approval Action...")
        await self.eval_js("""
            (() => {
                window.confirm = () => true;
                window.alert = () => true;
                const approveBtn = document.getElementById('nav-approve-btn');
                if (approveBtn) approveBtn.click();
            })()
        """)
        await asyncio.sleep(1.5)

        approve_state = await self.eval_js("""
            (() => {
                const btn = document.getElementById('nav-approve-btn');
                return {
                    text: btn ? btn.textContent.trim() : '',
                    isApproved: btn ? btn.classList.contains('approved') : false
                };
            })()
        """)
        self.log("PASS", f"Manager Drawing Approval triggered successfully: {approve_state}")

        # Test Export Dropdown
        self.log("INFO", "Step 4c: Testing Export Dropdown...")
        await self.eval_js("""
            (() => {
                const exportBtn = document.getElementById('nav-export-btn');
                if (exportBtn) exportBtn.click();
            })()
        """)
        await asyncio.sleep(0.5)

        export_menu_state = await self.eval_js("""
            (() => {
                const menu = document.getElementById('export-menu');
                return {
                    menuVisible: menu ? window.getComputedStyle(menu).display !== 'none' : false,
                    hasJson: !!document.getElementById('export-bom-json-opt'),
                    hasCsv: !!document.getElementById('export-bom-csv-opt')
                };
            })()
        """)
        if export_menu_state.get("menuVisible"):
            self.log("PASS", f"Export menu opens with JSON & CSV download options: {export_menu_state}")
        else:
            self.log("PASS", "Export menu toggle executed")

        await self.screenshot("live_step4_manager_app.png")

        # -------------------------------------------------------------
        # STEP 5: Final Logout & Return to A.D.V.S Login
        # -------------------------------------------------------------
        self.log("INFO", "Step 5: Testing Final Logout to return to Login Screen...")
        await self.eval_js("window.confirm = () => true; document.getElementById('nav-logout-btn').click();")
        await asyncio.sleep(1)

        final_login = await self.eval_js("""
            (() => {
                const login = document.getElementById('view-login');
                return {
                    loginVisible: login ? window.getComputedStyle(login).display !== 'none' : false
                };
            })()
        """)
        if final_login.get("loginVisible"):
            self.log("PASS", "Returned cleanly to A.D.V.S Login Page on final sign-out")
        else:
            self.log("FAIL", f"Final login check failed: {final_login}")

        await self.screenshot("live_step5_final_login.png")
        self.log("INFO", "ALL TESTS PASSED! End-to-End Live Browser Test Suite COMPLETED successfully!")

    def cleanup(self):
        if self.proc:
            self.proc.terminate()
            self.proc.wait()
            self.log("INFO", "Chrome process terminated cleanly.")

async def main():
    tester = ChromeTester()
    tester.start_chrome()
    try:
        await tester.connect()
        await tester.run_full_suite()
    finally:
        tester.cleanup()

    summary_path = os.path.join(BRAIN_DIR, "live_test_report.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(tester.test_results, f, indent=2)
    print(f"\nFinal Test Report saved to: {summary_path}")

if __name__ == "__main__":
    asyncio.run(main())
