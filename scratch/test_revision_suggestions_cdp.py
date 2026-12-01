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
BASE_URL = "http://127.0.0.1:7500"
SCREENSHOTS_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "assets", "screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

class RevisionTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_rev_{int(time.time())}")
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

    async def send(self, method, params=None):
        self.req_id += 1
        payload = {"id": self.req_id, "method": method}
        if params:
            payload["params"] = params
        await self.ws.send(json.dumps(payload))
        while True:
            raw = await self.ws.recv()
            msg = json.loads(raw)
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
    tester = RevisionTester()
    try:
        tester.start_chrome()
        await tester.connect()

        print("\n--- Navigating to http://127.0.0.1:7500 ---")
        await tester.navigate("http://127.0.0.1:7500")

        # 1. Login as Originator
        print("\n--- Logging in as Originator ---")
        await tester.evaluate("""
            document.getElementById('login-username-input').value = 'dhanush@company.com';
            document.getElementById('login-password-input').value = 'Dhanush@1001';
            document.getElementById('login-submit-btn').click();
        """)
        await asyncio.sleep(2.5)

        # 2. Open Import Modal
        print("\n--- Opening Import Modal ---")
        await tester.evaluate("""
            document.getElementById('nav-import-btn').click();
        """)
        await asyncio.sleep(1.5)

        # Set doc ID to '1033-PR-PID-061_Rev.5' which exists in MongoDB with REV_05
        print("\n--- Setting Doc ID to '1033-PR-PID-061_Rev.5' and focusing Revision input ---")
        await tester.evaluate("""
            const docInput = document.getElementById('import-doc-id-input');
            const revInput = document.getElementById('import-revision-input');
            docInput.value = '1033-PR-PID-061_Rev.5';
            docInput.dispatchEvent(new Event('input', { bubbles: true }));
            docInput.dispatchEvent(new Event('change', { bubbles: true }));
            revInput.focus();
            revInput.dispatchEvent(new Event('focus', { bubbles: true }));
        """)
        await asyncio.sleep(1.5)

        # Check suggestions popup visibility and contents
        is_popup_visible = await tester.evaluate("""
            (() => {
                const popup = document.getElementById('import-rev-suggestions');
                return Boolean(popup && !popup.classList.contains('hidden') && popup.children.length > 0);
            })()
        """)
        items_count = await tester.evaluate("""
            (() => {
                const popup = document.getElementById('import-rev-suggestions');
                return popup ? popup.querySelectorAll('.import-doc-suggest-item').length : 0;
            })()
        """)
        first_item_text = await tester.evaluate("""
            (() => {
                const popup = document.getElementById('import-rev-suggestions');
                const first = popup ? popup.querySelector('.import-doc-suggest-item') : null;
                return first ? first.innerText : '';
            })()
        """)

        print(f"Revision suggestions popup visible: {is_popup_visible}")
        print(f"Suggestions count: {items_count}")
        print(f"First suggestion text: {str(first_item_text).replace(chr(10), ' | ')}")
        assert is_popup_visible is True, "Revision suggestions popup must be visible"

        # Capture screenshot
        shot_path = os.path.join(SCREENSHOTS_DIR, "revision_suggestions_dropdown.png")
        await tester.screenshot(shot_path)

        # Test selecting a suggestion
        print("\n--- Clicking the first suggestion ---")
        await tester.evaluate("""
            (() => {
                const popup = document.getElementById('import-rev-suggestions');
                const first = popup ? popup.querySelector('.import-doc-suggest-item') : null;
                if (first) first.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
            })()
        """)
        await asyncio.sleep(1.0)

        selected_rev = await tester.evaluate("document.getElementById('import-revision-input').value")
        rev_status_text = await tester.evaluate("document.getElementById('import-rev-status')?.textContent")
        print(f"Selected revision: '{selected_rev}'")
        print(f"Revision status badge: '{rev_status_text}'")

        shot_selected_path = os.path.join(SCREENSHOTS_DIR, "revision_selected_status.png")
        await tester.screenshot(shot_selected_path)

        print("\n=== REVISION SUGGESTIONS CDP TEST PASSED PERFECTLY! ===")

    finally:
        tester.close()

if __name__ == "__main__":
    asyncio.run(main())
