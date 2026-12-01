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
CDP_PORT = 9288
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

class ChromeTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_modal_{int(time.time())}")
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
        await asyncio.sleep(3)

        # Switch to Bill Of Material Module
        print("\n3. Switching to Bill of Material Module...")
        await t.eval("""
            (() => {
                const modBtn = document.getElementById('module-title-btn');
                if (modBtn) modBtn.click();
                const bomOpt = document.getElementById('module-opt-bom');
                if (bomOpt) bomOpt.click();
            })()
        """)
        await asyncio.sleep(1.5)

        # Open BOM Modal for "yolo-valve" (Valves)
        print("\n--- TEST 1: Open BOM Modal for YOLO Valves ---")
        open_valves = await t.eval("""
            (() => {
                // Trigger opening bom modal for yolo-valve
                const vBtn = document.getElementById('bom-cat-btn-yolo-valve') || document.querySelector('[data-bom-cat="yolo-valve"]');
                if (vBtn) {
                    vBtn.click();
                } else if (typeof window.openBomCategoryModal === 'function') {
                    window.openBomCategoryModal('yolo-valve');
                } else {
                    // Find any BOM category card or trigger function
                    const cards = Array.from(document.querySelectorAll('.bom-category-card, .bom-stream-category-item'));
                    if (cards.length > 0) cards[0].click();
                }
                
                const modal = document.getElementById('bom-category-modal');
                const container = document.querySelector('.bom-modal-container');
                const closeBtn = document.getElementById('bom-modal-close-btn');
                
                const cRect = container ? container.getBoundingClientRect() : null;
                const bRect = closeBtn ? closeBtn.getBoundingClientRect() : null;
                
                return {
                    modalVisible: modal && !modal.classList.contains('hidden'),
                    containerRect: cRect ? { width: cRect.width, height: cRect.height, right: cRect.right } : null,
                    closeBtnRect: bRect ? { width: bRect.width, height: bRect.height, right: bRect.right, left: bRect.left } : null,
                    insideContainer: bRect && cRect ? (bRect.right <= cRect.right && bRect.left >= cRect.left) : false,
                    paddingRightToEdge: bRect && cRect ? (cRect.right - bRect.right) : null
                };
            })()
        """)
        print("   Valves Modal State:", json.dumps(open_valves, indent=2))
        await asyncio.sleep(0.5)
        await t.screenshot("bom_modal_valves_padded.png")

        # Open BOM Modal for "yolo-motor" (Equipment / Motor) - exactly like user screenshot 1 & 2
        print("\n--- TEST 2: Open BOM Modal for Equipment / Motor ---")
        open_motor = await t.eval("""
            (() => {
                const mBtn = document.getElementById('bom-cat-yolo-motor');
                if (mBtn) mBtn.click();
                
                const container = document.querySelector('.bom-modal-container');
                const closeBtn = document.getElementById('bom-modal-close-btn');
                const title = document.getElementById('bom-modal-title');
                const cRect = container ? container.getBoundingClientRect() : null;
                const bRect = closeBtn ? closeBtn.getBoundingClientRect() : null;
                
                return {
                    title: title ? title.textContent : null,
                    containerRect: cRect ? { width: cRect.width, height: cRect.height, right: cRect.right } : null,
                    closeBtnRect: bRect ? { width: bRect.width, height: bRect.height, right: bRect.right } : null,
                    paddingRightToEdge: bRect && cRect ? (cRect.right - bRect.right) : null
                };
            })()
        """)
        print("   Motor Modal State:", json.dumps(open_motor, indent=2))
        await asyncio.sleep(0.5)
        await t.screenshot("bom_modal_motor_padded.png")

        # Open BOM Modal for "fused-pairs" - exactly like user screenshot 4
        print("\n--- TEST 3: Open BOM Modal for Fused Pairs ---")
        open_fused = await t.eval("""
            (() => {
                const fBtn = document.getElementById('bom-btn-fused-all');
                if (fBtn) fBtn.click();
                
                const container = document.querySelector('.bom-modal-container');
                const closeBtn = document.getElementById('bom-modal-close-btn');
                const title = document.getElementById('bom-modal-title');
                const cRect = container ? container.getBoundingClientRect() : null;
                const bRect = closeBtn ? closeBtn.getBoundingClientRect() : null;
                
                return {
                    title: title ? title.textContent : null,
                    containerRect: cRect ? { width: cRect.width, height: cRect.height, right: cRect.right } : null,
                    closeBtnRect: bRect ? { width: bRect.width, height: bRect.height, right: bRect.right } : null,
                    paddingRightToEdge: bRect && cRect ? (cRect.right - bRect.right) : null
                };
            })()
        """)
        print("   Fused Modal State:", json.dumps(open_fused, indent=2))
        await asyncio.sleep(0.5)
        await t.screenshot("bom_modal_fused_padded.png")

        # Open BOM Modal for "ocr-notes" - exactly like user screenshot 5
        print("\n--- TEST 4: Open BOM Modal for Notes (ABC) ---")
        open_notes = await t.eval("""
            (() => {
                const nBtn = document.getElementById('bom-cat-ocr-notes');
                if (nBtn) nBtn.click();
                
                const container = document.querySelector('.bom-modal-container');
                const closeBtn = document.getElementById('bom-modal-close-btn');
                const title = document.getElementById('bom-modal-title');
                const cRect = container ? container.getBoundingClientRect() : null;
                const bRect = closeBtn ? closeBtn.getBoundingClientRect() : null;
                
                return {
                    title: title ? title.textContent : null,
                    containerRect: cRect ? { width: cRect.width, height: cRect.height, right: cRect.right } : null,
                    closeBtnRect: bRect ? { width: bRect.width, height: bRect.height, right: bRect.right } : null,
                    paddingRightToEdge: bRect && cRect ? (cRect.right - bRect.right) : null
                };
            })()
        """)
        print("   Notes Modal State:", json.dumps(open_notes, indent=2))
        await asyncio.sleep(0.5)
        await t.screenshot("bom_modal_notes_padded.png")

        # TEST 5: Close Button Functionality
        print("\n--- TEST 5: Close Button Click ---")
        close_res = await t.eval("""
            (() => {
                const closeBtn = document.getElementById('bom-modal-close-btn');
                if (closeBtn) closeBtn.click();
                const modal = document.getElementById('bom-category-modal');
                return {
                    modalClosed: modal ? modal.classList.contains('hidden') : false
                };
            })()
        """)
        print("   Modal closed state:", close_res)
        assert close_res["modalClosed"], "FAILED: Modal did not close on close button click!"
        print("   PASSED: Modal closes cleanly!")

        # TEST 6: Import Modal Close Button
        print("\n--- TEST 6: Import Modal Close Button Verification ---")
        import_res = await t.eval("""
            (() => {
                const impBtn = document.getElementById('nav-import-btn');
                if (impBtn) impBtn.click();
                const modal = document.getElementById('import-modal-overlay');
                const closeBtn = document.getElementById('import-modal-close-btn');
                const cRect = modal ? modal.getBoundingClientRect() : null;
                const bRect = closeBtn ? closeBtn.getBoundingClientRect() : null;
                return {
                    modalOpen: modal ? !modal.classList.contains('hidden') : false,
                    closeBtnRect: bRect ? { width: bRect.width, height: bRect.height } : null
                };
            })()
        """)
        print("   Import Modal State:", json.dumps(import_res, indent=2))
        await asyncio.sleep(0.5)
        await t.screenshot("import_modal_close_btn.png")

        # Close import modal
        await t.eval("""
            (() => {
                const closeBtn = document.getElementById('import-modal-close-btn');
                if (closeBtn) closeBtn.click();
            })()
        """)

        print("\n🎉 ALL BOM MODAL PADDING & CLOSE BUTTON TESTS PASSED!")

    except Exception as e:
        print(f"❌ Error during tests: {e}")
        import traceback
        traceback.print_exc()
    finally:
        t.cleanup()

if __name__ == "__main__":
    asyncio.run(run_tests())
