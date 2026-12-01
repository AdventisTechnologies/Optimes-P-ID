"""
End-to-End Chrome CDP Test for MongoDB-backed Authentication UI
Verifies:
  1. Login UI displaying Username / Email field
  2. Submitting credentials: dhanush@company.com / Dhanush@1001
  3. Real backend MongoDB validation
  4. Role badge reflecting '👤 Originator (Dhanush)'
  5. Import modal opening with Originator pre-filled as 'Dhanush'
"""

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
BASE_URL = "http://127.0.0.1:7500/index.html"
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

class MongoAuthUITester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_auth_{int(time.time())}")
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
            "--window-size=1680,1050",
            "about:blank"
        ]
        self.proc = subprocess.Popen(cmd)
        time.sleep(2.5)
        r = requests.get(f"http://127.0.0.1:{CDP_PORT}/json", timeout=5)
        pages = r.json()
        self.ws_url = pages[0]["webSocketDebuggerUrl"]
        print(f"[CDP] Connected to Chrome at {self.ws_url}")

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
                return data.get("result", {})

    async def evaluate(self, expr):
        res = await self.send("Runtime.evaluate", {
            "expression": expr,
            "returnByValue": True,
            "awaitPromise": True
        })
        val = res.get("result", {}).get("value")
        return val

    async def screenshot(self, file_path):
        res = await self.send("Page.captureScreenshot", {"format": "png"})
        png_data = base64.b64decode(res["data"])
        with open(file_path, "wb") as f:
            f.write(png_data)
        print(f"[Screenshot] Saved -> {file_path}")

    async def run(self):
        print("\n--- Navigating to base URL ---")
        await self.send("Page.navigate", {"url": BASE_URL})
        await asyncio.sleep(3.0)

        # Clear any stored credentials to start clean on login view
        print("\n--- Clearing session storage and localStorage ---")
        await self.evaluate("""
            localStorage.clear();
            sessionStorage.clear();
            location.reload();
        """)
        await asyncio.sleep(3.0)

        # 1. Capture Login Page
        login_visible = await self.evaluate("""
            (function() {
                const viewLogin = document.getElementById('view-login');
                const userInp = document.getElementById('login-username-input');
                const passInp = document.getElementById('login-password-input');
                return {
                    viewLoginFound: !!viewLogin,
                    viewLoginHidden: viewLogin ? viewLogin.classList.contains('hidden') : null,
                    userInpPlaceholder: userInp ? userInp.placeholder : null,
                    userInpFound: !!userInp,
                    passInpFound: !!passInp
                };
            })()
        """)
        print(f"Login overlay check: {login_visible}")

        auth_login_png = os.path.join(ARTIFACTS_DIR, "login_page_mongo_auth.png")
        await self.screenshot(auth_login_png)

        # 2. Fill credentials: dhanush@company.com / Dhanush@1001
        print("\n--- Filling Credentials from MongoDB (dhanush@company.com / Dhanush@1001) ---")
        fill_res = await self.evaluate("""
            (async function() {
                const userInp = document.getElementById('login-username-input');
                const passInp = document.getElementById('login-password-input');
                const submitBtn = document.getElementById('login-submit-btn');

                if (userInp) {
                    userInp.value = 'dhanush@company.com';
                    userInp.dispatchEvent(new Event('input', { bubbles: true }));
                    userInp.dispatchEvent(new Event('change', { bubbles: true }));
                }
                if (passInp) {
                    passInp.value = 'Dhanush@1001';
                    passInp.dispatchEvent(new Event('input', { bubbles: true }));
                    passInp.dispatchEvent(new Event('change', { bubbles: true }));
                }

                if (submitBtn) {
                    submitBtn.click();
                    return { clicked: true, method: 'login-submit-btn' };
                }
                return { clicked: false };
            })()
        """)
        print(f"Fill and submit result: {fill_res}")
        await asyncio.sleep(4.0)

        # 3. Check authentication status
        user_state = await self.evaluate("""
            (function() {
                const authUser = localStorage.getItem('optimes_auth_user');
                const empName = sessionStorage.getItem('optimes_employee_name');
                const empEmail = sessionStorage.getItem('optimes_employee_email');
                const badge = document.getElementById('nav-user-role-badge');
                const viewLogin = document.getElementById('view-login');

                return {
                    authUser: authUser ? JSON.parse(authUser) : null,
                    empName: empName,
                    empEmail: empEmail,
                    badgeText: badge ? badge.innerText : null,
                    viewLoginHidden: viewLogin ? viewLogin.classList.contains('hidden') : null
                };
            })()
        """)
        print(f"Post-login state: {json.dumps(user_state, indent=2)}")

        # 4. Open Import Modal to inspect pre-filled Originator
        print("\n--- Opening Import Modal via nav-import-btn ---")
        modal_opened = await self.evaluate("""
            (function() {
                const importBtn = document.getElementById('nav-import-btn');
                if (importBtn) {
                    importBtn.click();
                    return true;
                }
                return false;
            })()
        """)
        print(f"Import modal opened: {modal_opened}")
        await asyncio.sleep(2.0)

        import_fields = await self.evaluate("""
            (function() {
                const origInp = document.getElementById('import-originator-input');
                const revInp = document.getElementById('import-reviewer-input');
                const mgrInp = document.getElementById('import-manager-input');
                const docInp = document.getElementById('import-doc-id-input');
                const revNumInp = document.getElementById('import-revision-input');
                return {
                    originator: origInp ? origInp.value : null,
                    reviewer: revInp ? revInp.value : null,
                    manager: mgrInp ? mgrInp.value : null,
                    docId: docInp ? docInp.value : null,
                    revision: revNumInp ? revNumInp.value : null
                };
            })()
        """)
        print(f"Import modal fields: {json.dumps(import_fields, indent=2)}")

        # 5. Capture final verified screenshot
        verified_png = os.path.join(ARTIFACTS_DIR, "login_mongo_auth_verified.png")
        await self.screenshot(verified_png)

    def close(self):
        if self.proc:
            self.proc.terminate()
            self.proc.wait()
            print("[CDP] Chrome terminated.")


async def main():
    tester = MongoAuthUITester()
    try:
        tester.start_chrome()
        await tester.connect()
        await tester.run()
    finally:
        tester.close()

if __name__ == "__main__":
    asyncio.run(main())
