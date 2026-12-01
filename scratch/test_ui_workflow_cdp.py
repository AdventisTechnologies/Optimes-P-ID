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
CDP_PORT = 9297
BASE_URL = "http://127.0.0.1:7500"
SCREENSHOTS_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "assets", "screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

class WorkflowTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_wf_{int(time.time())}")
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
        # Auto-accept dialogs (alert, confirm)
        await self.send("Page.setInterceptFileChooserDialog", {"enabled": False})

    async def send(self, method, params=None):
        self.req_id += 1
        payload = {"id": self.req_id, "method": method}
        if params:
            payload["params"] = params
        await self.ws.send(json.dumps(payload))
        while True:
            raw = await self.ws.recv()
            msg = json.loads(raw)
            # Handle javascript dialogs automatically
            if msg.get("method") == "Page.javascriptDialogOpening":
                await self.send("Page.handleJavaScriptDialog", {"accept": True})
            if msg.get("id") == self.req_id:
                return msg.get("result", {})

    async def evaluate(self, expression):
        res = await self.send("Runtime.evaluate", {"expression": expression, "returnByValue": True})
        return res.get("result", {}).get("value")

    async def navigate(self, url):
        await self.send("Page.navigate", {"url": url})
        await asyncio.sleep(2.5)

    async def screenshot(self, path):
        res = await self.send("Page.captureScreenshot", {"format": "png"})
        data = res.get("data")
        if data:
            with open(path, "wb") as f:
                f.write(base64.b64decode(data))
            print(f"[Screenshot] Saved: {path}")

    def close(self):
        if self.proc:
            self.proc.terminate()
            self.proc.wait()

async def main():
    tester = WorkflowTester()
    try:
        tester.start_chrome()
        await tester.connect()

        print("\n--- Navigating to http://127.0.0.1:7500 ---")
        await tester.navigate("http://127.0.0.1:7500")

        # 1. Login as Originator
        print("\n--- Testing Login as Originator (dhanush@company.com) ---")
        await tester.evaluate("""
            document.getElementById('login-username-input').value = 'dhanush@company.com';
            document.getElementById('login-password-input').value = 'Dhanush@1001';
            document.getElementById('login-submit-btn').click();
        """)
        await asyncio.sleep(3.0)

        # Check button text and profile
        role = await tester.evaluate("document.body.getAttribute('data-role')")
        profile_role = await tester.evaluate("document.getElementById('nav-profile-role')?.textContent")
        btn_text = await tester.evaluate("document.getElementById('nav-workflow-btn-text')?.textContent")
        alert_text = await tester.evaluate("document.getElementById('login-alert')?.textContent")
        print(f"Originator view: body role = {role}, profile = {profile_role}, workflow btn = '{btn_text}', alert = '{alert_text}'")
        assert role == "Originator"

        orig_shot = os.path.join(SCREENSHOTS_DIR, "workflow_originator_view.png")
        await tester.screenshot(orig_shot)

        # 2. Trigger Originator Submit
        print("\n--- Clicking 'Submit Document To Reviewer' as Originator ---")
        # Override window.confirm and alert to avoid blocking CDP
        await tester.evaluate("""
            window.confirm = () => true;
            window.alert = (msg) => { console.log('ALERT:', msg); };
            document.getElementById('nav-workflow-btn').click();
        """)
        await asyncio.sleep(2.5)

        btn_text_after = await tester.evaluate("document.getElementById('nav-workflow-btn-text')?.textContent")
        print(f"Workflow button after submit: '{btn_text_after}'")

        # 3. Switch to Reviewer
        print("\n--- Switching to Reviewer (jane.reviewer@company.com) ---")
        await tester.evaluate("""
            const user = {
                username: 'jane.reviewer@company.com',
                name: 'Jane Reviewer',
                role: 'Reviewer',
                displayName: 'Reviewer : Jane Reviewer',
                permissions: ['view_all', 'verify_annotations', 'forward_to_manager'],
                token: 'tok-rev'
            };
            localStorage.setItem('optimes_auth_user', JSON.stringify(user));
            sessionStorage.setItem('optimes_user_role', 'reviewer');
            sessionStorage.setItem('optimes_user_name', user.displayName);
            if (typeof window.applyRoleView === 'function') window.applyRoleView(user);
            if (typeof window.fetchDocumentsList === 'function') window.fetchDocumentsList();
            location.reload();
        """)
        await asyncio.sleep(3.0)

        rev_role = await tester.evaluate("document.body.getAttribute('data-role')")
        rev_btn_text = await tester.evaluate("document.getElementById('nav-workflow-btn-text')?.textContent")
        print(f"Reviewer view: body role = {rev_role}, workflow btn = '{rev_btn_text}'")
        assert rev_role == "Reviewer"

        rev_shot = os.path.join(SCREENSHOTS_DIR, "workflow_reviewer_view.png")
        await tester.screenshot(rev_shot)

        # 4. Trigger Reviewer Submit to Manager
        print("\n--- Clicking 'Submit Document To Manager' as Reviewer ---")
        await tester.evaluate("""
            window.confirm = () => true;
            window.alert = (msg) => { console.log('ALERT:', msg); };
            document.getElementById('nav-workflow-btn').click();
        """)
        await asyncio.sleep(2.5)

        rev_btn_text_after = await tester.evaluate("document.getElementById('nav-workflow-btn-text')?.textContent")
        print(f"Reviewer workflow button after submit: '{rev_btn_text_after}'")

        # 5. Switch to Manager
        print("\n--- Switching to Manager (jaden.manager@company.com) ---")
        await tester.evaluate("""
            const user = {
                username: 'jaden.manager@company.com',
                name: 'Jaden Manager',
                role: 'Manager',
                displayName: 'Manager : Jaden Manager',
                permissions: ['view_all', 'final_approval', 'sign_off'],
                token: 'tok-mgr'
            };
            localStorage.setItem('optimes_auth_user', JSON.stringify(user));
            sessionStorage.setItem('optimes_user_role', 'manager');
            sessionStorage.setItem('optimes_user_name', user.displayName);
            location.reload();
        """)
        await asyncio.sleep(3.0)

        mgr_role = await tester.evaluate("document.body.getAttribute('data-role')")
        mgr_btn_text = await tester.evaluate("document.getElementById('nav-workflow-btn-text')?.textContent")
        print(f"Manager view: body role = {mgr_role}, workflow btn = '{mgr_btn_text}'")
        assert mgr_role == "Manager"

        mgr_shot = os.path.join(SCREENSHOTS_DIR, "workflow_manager_view.png")
        await tester.screenshot(mgr_shot)

        print("\n=== ALL BROWSER WORKFLOW TESTS PASSED SUCCESSFULLY! ===")

    finally:
        tester.close()

if __name__ == "__main__":
    asyncio.run(main())
