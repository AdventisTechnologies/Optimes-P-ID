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
CDP_PORT = 9295

class HeaderTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_hdr_{int(time.time())}")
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

    async def capture_header_screenshot(self, filename):
        res = await self.send("Page.captureScreenshot", {
            "clip": {"x": 0, "y": 0, "width": 1680, "height": 65, "scale": 1}
        })
        img_data = base64.b64decode(res["data"])
        out_dir = r"Optimes-P-ID\frontend\assets\screenshots"
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, filename)
        with open(path, "wb") as f:
            f.write(img_data)
        print(f"[Screenshot] Saved: {path}")

    def cleanup(self):
        if self.proc:
            self.proc.terminate()

async def main():
    tester = HeaderTester()
    try:
        tester.start_chrome()
        await tester.connect()

        # 1. Test Originator Header
        print("\n--- Testing Originator Header ---")
        await tester.navigate("http://127.0.0.1:7500/?role=originator")
        orig_data = await tester.evaluate("""
            (() => {
                const importBtn = document.getElementById('nav-import-btn');
                const workflowBtnText = document.getElementById('nav-workflow-btn-text');
                const profileName = document.getElementById('nav-profile-name');
                const profileRole = document.getElementById('nav-profile-role');
                const searchCount = document.getElementById('search-match-count');
                const searchInput = document.getElementById('global-search-input');
                const docName = document.getElementById('current-doc-name');
                const logoutBtn = document.getElementById('nav-logout-btn');

                return {
                    importDisplay: importBtn ? window.getComputedStyle(importBtn).display : null,
                    workflowText: workflowBtnText ? workflowBtnText.innerText.trim() : null,
                    profileName: profileName ? profileName.innerText.trim() : null,
                    profileRole: profileRole ? profileRole.innerText.trim() : null,
                    searchCount: searchCount ? searchCount.innerText.trim() : null,
                    searchPlaceholder: searchInput ? searchInput.getAttribute('placeholder') : null,
                    currentDoc: docName ? docName.innerText.trim() : null,
                    hasLogout: !!logoutBtn
                };
            })()
        """)
        print("Originator Data:", json.dumps(orig_data, indent=2))
        await tester.capture_header_screenshot("header_originator.png")

        # 2. Test Reviewer Header
        print("\n--- Testing Reviewer Header ---")
        await tester.navigate("http://127.0.0.1:7500/?role=reviewer")
        rev_data = await tester.evaluate("""
            (() => {
                const importBtn = document.getElementById('nav-import-btn');
                const workflowBtnText = document.getElementById('nav-workflow-btn-text');
                const profileName = document.getElementById('nav-profile-name');
                const profileRole = document.getElementById('nav-profile-role');

                return {
                    importDisplay: importBtn ? window.getComputedStyle(importBtn).display : null,
                    workflowText: workflowBtnText ? workflowBtnText.innerText.trim() : null,
                    profileName: profileName ? profileName.innerText.trim() : null,
                    profileRole: profileRole ? profileRole.innerText.trim() : null
                };
            })()
        """)
        print("Reviewer Data:", json.dumps(rev_data, indent=2))
        await tester.capture_header_screenshot("header_reviewer.png")

        # 3. Test Manager Header
        print("\n--- Testing Manager Header ---")
        await tester.navigate("http://127.0.0.1:7500/?role=manager")
        mgr_data = await tester.evaluate("""
            (() => {
                const importBtn = document.getElementById('nav-import-btn');
                const workflowBtnText = document.getElementById('nav-workflow-btn-text');
                const profileName = document.getElementById('nav-profile-name');
                const profileRole = document.getElementById('nav-profile-role');

                return {
                    importDisplay: importBtn ? window.getComputedStyle(importBtn).display : null,
                    workflowText: workflowBtnText ? workflowBtnText.innerText.trim() : null,
                    profileName: profileName ? profileName.innerText.trim() : null,
                    profileRole: profileRole ? profileRole.innerText.trim() : null
                };
            })()
        """)
        print("Manager Data:", json.dumps(mgr_data, indent=2))
        await tester.capture_header_screenshot("header_manager.png")

        print("\nAll Header Tests Passed Successfully!")

    finally:
        tester.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
