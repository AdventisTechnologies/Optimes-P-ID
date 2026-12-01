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
CDP_PORT = 9277
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

class ChromeTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_clean_{int(time.time())}")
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
                return { hasForm: !!form };
            })()
        """)
        print("   Login triggered:", login_res)
        await asyncio.sleep(2.5)

        # Check Viewer is active
        viewer_status = await t.eval("""
            (() => {
                const viewer = document.getElementById('view-main-viewer');
                return {
                    viewerVisible: viewer && !viewer.classList.contains('hidden'),
                    display: viewer ? window.getComputedStyle(viewer).display : null
                };
            })()
        """)
        print("3. Main Viewer Status:", viewer_status)

        # TEST 1: Change View Menu
        print("\n--- TEST 1: Change View Options Verification ---")
        open_cv = await t.eval("""
            (() => {
                const cvBtn = document.getElementById('change-view-btn');
                const cvMenu = document.getElementById('change-view-menu');
                if (cvBtn) cvBtn.click();
                
                const buttons = Array.from(document.querySelectorAll('#change-view-menu .layer-opt-btn'));
                const layers = buttons.map(b => ({
                    id: b.id,
                    data_layer: b.getAttribute('data-layer'),
                    label: b.querySelector('.layer-label')?.textContent.trim()
                }));
                const hasLines = !!document.getElementById('layer-lines');
                const hasArrows = !!document.getElementById('layer-arrows');
                const hasContra = !!document.getElementById('layer-contra');

                return {
                    menuOpen: cvMenu && !cvMenu.classList.contains('hidden'),
                    totalLayers: layers.length,
                    layers: layers,
                    hasLines: hasLines,
                    hasArrows: hasArrows,
                    hasContra: hasContra
                };
            })()
        """)
        print("   Change View Menu State:", json.dumps(open_cv, indent=2))
        assert not open_cv["hasLines"], "FAILED: layer-lines still present!"
        assert not open_cv["hasArrows"], "FAILED: layer-arrows still present!"
        assert not open_cv["hasContra"], "FAILED: layer-contra still present!"
        assert open_cv["totalLayers"] == 6, f"FAILED: Expected 6 layers, got {open_cv['totalLayers']}"
        print("   PASSED: Lines, Arrows, and Contra successfully removed from Change View!")

        await asyncio.sleep(0.5)
        await t.screenshot("change_view_cleaned.png")

        # Close Change View menu
        await t.eval("""
            (() => {
                const cvMenu = document.getElementById('change-view-menu');
                if (cvMenu) cvMenu.classList.add('hidden');
            })()
        """)
        await asyncio.sleep(0.5)

        # TEST 2: Export Menu - No JSON Exports
        print("\n--- TEST 2: Export Options Verification (No JSON) ---")
        open_export = await t.eval("""
            (() => {
                const modBtn = document.getElementById('module-title-btn');
                if (modBtn) modBtn.click();
                const expWrapper = document.getElementById('module-export-wrapper');
                const expMenu = document.getElementById('export-menu');
                if (expMenu) expMenu.classList.remove('hidden');

                const exportBtns = Array.from(document.querySelectorAll('#export-menu .export-opt-btn'));
                const options = exportBtns.map(b => ({
                    id: b.id,
                    type: b.getAttribute('data-type'),
                    name: b.querySelector('.export-opt-name')?.textContent.trim(),
                    desc: b.querySelector('.export-opt-desc')?.textContent.trim()
                }));

                const hasInstJson = !!document.getElementById('export-inst-json-opt');
                const hasBomJson = !!document.getElementById('export-bom-json-opt');
                const hasAllJson = !!document.getElementById('export-json-opt');

                return {
                    exportMenuOpen: expMenu && !expMenu.classList.contains('hidden'),
                    totalOptions: options.length,
                    options: options,
                    hasInstJson: hasInstJson,
                    hasBomJson: hasBomJson,
                    hasAllJson: hasAllJson
                };
            })()
        """)
        print("   Export Menu State:", json.dumps(open_export, indent=2))
        assert not open_export["hasInstJson"], "FAILED: export-inst-json-opt still present!"
        assert not open_export["hasBomJson"], "FAILED: export-bom-json-opt still present!"
        assert not open_export["hasAllJson"], "FAILED: export-json-opt still present!"
        assert open_export["totalOptions"] == 5, f"FAILED: Expected 5 export options, got {open_export['totalOptions']}"
        print("   PASSED: All JSON export options removed! Only CSV, PDF, and ZIP remain.")

        await asyncio.sleep(0.5)
        await t.screenshot("export_menu_no_json.png")

        # TEST 3: Validation Report Page - No JSON Export
        print("\n--- TEST 3: Validation Report Verification (No JSON Export) ---")
        nav_val = await t.eval("""
            (() => {
                const valOpt = document.getElementById('module-opt-validation');
                if (valOpt) valOpt.click();
                
                const valView = document.getElementById('view-validation-report');
                const hasValJson = !!document.getElementById('val-rep-export-json');
                const hasValCsv = !!document.getElementById('val-rep-export-csv');

                return {
                    valViewVisible: valView && !valView.classList.contains('hidden'),
                    hasValJson: hasValJson,
                    hasValCsv: hasValCsv
                };
            })()
        """)
        print("   Validation Report State:", json.dumps(nav_val, indent=2))
        assert not nav_val["hasValJson"], "FAILED: val-rep-export-json still present!"
        assert nav_val["hasValCsv"], "FAILED: val-rep-export-csv missing!"
        print("   PASSED: Validation Report has Export CSV and NO Export JSON button!")

        await asyncio.sleep(0.8)
        await t.screenshot("validation_report_no_json.png")

        print("\n🎉 ALL TESTS PASSED SUCCESSFULLY! Everything verified.")

    except Exception as e:
        print(f"❌ Error during tests: {e}")
        import traceback
        traceback.print_exc()
    finally:
        t.cleanup()

if __name__ == "__main__":
    asyncio.run(run_tests())
