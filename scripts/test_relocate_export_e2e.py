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
CDP_PORT = 9265
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

class ChromeTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_exp_{int(time.time())}")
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

        # Login as Originator
        print("2. Logging in as Originator via form submit...")
        login_res = await t.eval("""
            (() => {
                const u = document.getElementById('login-username-input');
                const p = document.getElementById('login-password-input');
                const form = document.getElementById('advs-login-form');
                if (u) u.value = 'Originator';
                if (p) p.value = '123';
                if (form) form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
                return { submitted: true };
            })()
        """)
        print("Login status:", login_res)
        await asyncio.sleep(3.0)

        # 3. Check Top Nav bar for Export button
        print("3. Checking top-nav bar...")
        check_top_nav = await t.eval("""
            (() => {
                const navLeft = document.querySelector('.nav-left');
                const exportWrapperInTopNav = document.querySelector('.nav-left #export-dropdown-wrapper');
                const exportBtnInTopNav = document.querySelector('.nav-left #nav-export-btn');
                const children = navLeft ? Array.from(navLeft.children).map(c => c.id || c.className) : [];
                return {
                    hasExportWrapperInTopNav: exportWrapperInTopNav !== null,
                    hasExportBtnInTopNav: exportBtnInTopNav !== null,
                    navLeftChildren: children
                };
            })()
        """)
        print("Top Nav Check:", check_top_nav)

        # Capture top nav screenshot showing export is gone
        await t.screenshot("top_nav_no_export.png")

        # 4. Open Module Dropdown and inspect options
        print("4. Opening Module Dropdown Menu...")
        menu_info = await t.eval("""
            (() => {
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

        # Capture screenshot of module dropdown with Export option
        await t.screenshot("export_in_module_dropdown.png")

        # 5. Click on Export option to trigger Export Submenu
        print("5. Clicking Export option in module dropdown...")
        click_exp = await t.eval("""
            (() => {
                const expBtn = document.getElementById('module-opt-export');
                if (expBtn) {
                    expBtn.click();
                    return { clicked: true };
                }
                return { clicked: false };
            })()
        """)
        print("Export button clicked:", click_exp)
        await asyncio.sleep(0.8)

        # Check export menu visibility & format options
        exp_menu_state = await t.eval("""
            (() => {
                const menu = document.getElementById('export-menu');
                const badge = document.getElementById('export-active-doc-badge');
                const buttons = menu ? Array.from(menu.querySelectorAll('.export-opt-btn')).map(b => ({
                    id: b.id,
                    dataType: b.getAttribute('data-type'),
                    title: b.querySelector('.export-opt-name')?.textContent.trim()
                })) : [];
                return {
                    menuVisible: menu && !menu.classList.contains('hidden') && window.getComputedStyle(menu).display !== 'none',
                    activeDocBadge: badge ? badge.textContent.trim() : null,
                    totalExportOptions: buttons.length,
                    options: buttons
                };
            })()
        """)
        print("Export Menu State:", exp_menu_state)

        # Capture screenshot of Export flyout menu open
        await t.screenshot("export_flyout_menu_open.png")

        # 6. Click an export option (e.g. BOM CSV)
        print("6. Clicking 'Bill of Materials CSV' option...")
        click_opt = await t.eval("""
            (() => {
                const opt = document.getElementById('export-bom-csv-opt');
                if (opt) {
                    opt.click();
                    return { optClicked: true };
                }
                return { optClicked: false };
            })()
        """)
        print("Option clicked:", click_opt)
        await asyncio.sleep(1.0)

        # Capture screenshot showing toast notification
        await t.screenshot("export_action_toast.png")
        print("All tests completed successfully!")

    finally:
        t.cleanup()

if __name__ == "__main__":
    asyncio.run(run_tests())
