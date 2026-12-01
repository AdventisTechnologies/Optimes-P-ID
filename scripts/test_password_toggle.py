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

class PasswordToggleTester:
    def __init__(self, width=1280, height=800):
        self.width = width
        self.height = height
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_pw_toggle_{int(time.time())}")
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
            f"--window-size={self.width},{self.height}",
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
                return data

    async def eval_js(self, expression):
        res = await self.send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True
        })
        return res.get("result", {}).get("result", {}).get("value")

    async def screenshot_element(self, selector, filename):
        # Get bounding rect
        js = f"""
        (() => {{
            const el = document.querySelector('{selector}');
            if (!el) return null;
            const r = el.getBoundingClientRect();
            return {{x: r.x, y: r.y, width: r.width, height: r.height}};
        }})()
        """
        rect = await self.eval_js(js)
        if not rect:
            print(f"[Screenshot] Selector {selector} not found, doing full viewport")
            res = await self.send("Page.captureScreenshot", {"format": "png"})
        else:
            # Add padding
            pad = 20
            clip = {
                "x": max(0, rect["x"] - pad),
                "y": max(0, rect["y"] - pad),
                "width": rect["width"] + (pad * 2),
                "height": rect["height"] + (pad * 2),
                "scale": 1
            }
            res = await self.send("Page.captureScreenshot", {"format": "png", "clip": clip})

        b64 = res.get("result", {}).get("data", "")
        out_path = os.path.join(ARTIFACTS_DIR, filename)
        with open(out_path, "wb") as f:
            f.write(base64.b64decode(b64))
        print(f"[Screenshot] Saved: {out_path} ({len(b64)} bytes)")
        return out_path

    async def run(self):
        self.start_chrome()
        await self.connect()

        print("[Test] Navigating to http://127.0.0.1:7500/ ...")
        await self.send("Page.navigate", {"url": "http://127.0.0.1:7500/"})
        await asyncio.sleep(2.0)

        # Clear local storage to force login view
        await self.eval_js("""
        (() => {
            localStorage.removeItem("optimes_auth_user");
            sessionStorage.clear();
            const loginView = document.getElementById("view-login");
            if (loginView) loginView.classList.remove("hidden");
            const appView = document.getElementById("view-app");
            if (appView) appView.classList.add("hidden");
        })()
        """)
        await asyncio.sleep(0.5)

        # Fill in credentials
        await self.eval_js("""
        (() => {
            const u = document.getElementById("login-username-input");
            const p = document.getElementById("login-password-input");
            if (u) {
                u.value = "dhanush@company.com";
                u.dispatchEvent(new Event("input", { bubbles: true }));
            }
            if (p) {
                p.value = "OptimesPassword2026!";
                p.dispatchEvent(new Event("input", { bubbles: true }));
            }
        })()
        """)
        await asyncio.sleep(0.5)

        # Verify initial state
        initial_state = await self.eval_js("""
        (() => {
            const p = document.getElementById("login-password-input");
            const btn = document.getElementById("toggle-password-visibility-btn");
            const eyeShow = document.getElementById("eye-icon-show");
            const eyeHide = document.getElementById("eye-icon-hide");
            return {
                inputType: p ? p.getAttribute("type") : null,
                inputValue: p ? p.value : null,
                btnExists: !!btn,
                eyeShowVisible: eyeShow ? !eyeShow.classList.contains("hidden") : false,
                eyeHideVisible: eyeHide ? !eyeHide.classList.contains("hidden") : false
            };
        })()
        """)
        print(f"[Test] Initial state: {json.dumps(initial_state, indent=2)}")

        # Screenshot masked state
        await self.screenshot_element(".login-modal-card", "password_eye_icon_masked.png")

        # Click the toggle button
        print("[Test] Clicking password visibility toggle button...")
        toggle_res = await self.eval_js("""
        (() => {
            const btn = document.getElementById("toggle-password-visibility-btn");
            if (btn) {
                btn.click();
            }
            const p = document.getElementById("login-password-input");
            const eyeShow = document.getElementById("eye-icon-show");
            const eyeHide = document.getElementById("eye-icon-hide");
            return {
                inputType: p ? p.getAttribute("type") : null,
                inputValue: p ? p.value : null,
                eyeShowVisible: eyeShow ? !eyeShow.classList.contains("hidden") : false,
                eyeHideVisible: eyeHide ? !eyeHide.classList.contains("hidden") : false,
                btnTitle: btn ? btn.getAttribute("title") : null
            };
        })()
        """)
        print(f"[Test] State after 1st click (unmasked): {json.dumps(toggle_res, indent=2)}")
        await asyncio.sleep(0.5)

        # Screenshot unmasked state
        await self.screenshot_element(".login-modal-card", "password_eye_icon_unmasked.png")

        # Click toggle again to verify it hides
        toggle_res2 = await self.eval_js("""
        (() => {
            const btn = document.getElementById("toggle-password-visibility-btn");
            if (btn) {
                btn.click();
            }
            const p = document.getElementById("login-password-input");
            const eyeShow = document.getElementById("eye-icon-show");
            const eyeHide = document.getElementById("eye-icon-hide");
            return {
                inputType: p ? p.getAttribute("type") : null,
                inputValue: p ? p.value : null,
                eyeShowVisible: eyeShow ? !eyeShow.classList.contains("hidden") : false,
                eyeHideVisible: eyeHide ? !eyeHide.classList.contains("hidden") : false,
                btnTitle: btn ? btn.getAttribute("title") : null
            };
        })()
        """)
        print(f"[Test] State after 2nd click (masked again): {json.dumps(toggle_res2, indent=2)}")

        if self.proc:
            self.proc.terminate()

if __name__ == "__main__":
    tester = PasswordToggleTester()
    asyncio.run(tester.run())
