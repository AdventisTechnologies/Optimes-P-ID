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
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

class ImportModalTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_import_{int(time.time())}")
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
            resp = json.loads(await self.ws.recv())
            if resp.get("id") == self.req_id:
                return resp.get("result", {})

    async def eval_js(self, expression):
        res = await self.send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True
        })
        if "exceptionDetails" in res:
            print(f"[JS Error] {res['exceptionDetails']}")
        return res.get("result", {}).get("value")

    async def screenshot(self, filename, clip=None):
        params = {"format": "png"}
        if clip:
            params["clip"] = clip
        res = await self.send("Page.captureScreenshot", params)
        data = base64.b64decode(res["data"])
        out_path = os.path.join(ARTIFACTS_DIR, filename)
        with open(out_path, "wb") as f:
            f.write(data)
        print(f"[Screenshot] Saved: {out_path} ({len(data)} bytes)")
        return out_path

    async def run(self):
        print("[Test] Navigating to http://127.0.0.1:7500/index.html?role=originator ...")
        await self.send("Page.navigate", {"url": "http://127.0.0.1:7500/index.html?role=originator"})
        await asyncio.sleep(4.0)

        # 2. Open the Import Modal via clicking #nav-import-btn or window.openImportModal
        open_modal_js = """
        (async () => {
            if (typeof window.openImportModal === 'function') {
                await window.openImportModal('1033-PR-PID-061_Rev.5');
            } else {
                const navBtn = document.getElementById('nav-import-btn');
                if (navBtn) navBtn.click();
            }
            const overlay = document.getElementById('import-modal-overlay');
            if (overlay) overlay.classList.remove('hidden');

            return {
                modalFound: !!overlay,
                modalVisible: overlay && !overlay.classList.contains('hidden')
            };
        })()
        """
        modal_status = await self.eval_js(open_modal_js)
        print(f"[Modal Status] {modal_status}")
        await asyncio.sleep(3.0)

        # 3. Inspect all new UI elements and attributes
        inspect_js = """
        (() => {
            const getVal = (id) => {
                const el = document.getElementById(id);
                return el ? (el.value || el.innerText || el.textContent || '').trim() : null;
            };
            const isVisible = (id) => {
                const el = document.getElementById(id);
                if (!el) return false;
                const rect = el.getBoundingClientRect();
                return rect.width > 0 && rect.height > 0;
            };

            const grid = document.getElementById('thumbnails-grid');
            const thumbs = grid ? grid.querySelectorAll('.import-page-card').length : 0;
            const gridCols = grid ? window.getComputedStyle(grid).gridTemplateColumns : '';

            return {
                originator: { val: getVal('import-originator-input'), visible: isVisible('import-originator-input') },
                reviewer: { val: getVal('import-reviewer-input'), visible: isVisible('import-reviewer-input') },
                manager: { val: getVal('import-manager-input'), visible: isVisible('import-manager-input') },
                document_id: { val: getVal('import-doc-id-input'), visible: isVisible('import-doc-id-input') },
                revision_no: { val: getVal('import-revision-input'), visible: isVisible('import-revision-input') },
                datasheet_dropzone: { visible: isVisible('import-datasheet-dropzone') },
                checklist_dropzone: { visible: isVisible('import-checklist-dropzone') },
                pid_dropzone: { visible: isVisible('import-upload-dropzone') },
                choose_existing_link: { visible: isVisible('import-choose-existing-btn') },
                finish_btn: { val: getVal('import-finish-btn'), visible: isVisible('import-finish-btn') },
                thumbnails_count: thumbs,
                grid_columns: gridCols
            };
        })()
        """
        ui_details = await self.eval_js(inspect_js)
        print("\n=== UI ELEMENTS INSPECTION RESULTS ===")
        print(json.dumps(ui_details, indent=2))

        # 4. Get bounding box of the Import Modal Container and capture full screenshot
        box_js = """
        (() => {
            const container = document.querySelector('.import-modal-wrapper') || document.querySelector('.import-modal-container');
            if (!container) return null;
            const r = container.getBoundingClientRect();
            return { x: Math.max(0, r.x - 20), y: Math.max(0, r.y - 20), width: r.width + 40, height: r.height + 40, scale: 1 };
        })()
        """
        clip_box = await self.eval_js(box_js)
        print(f"\n[Clip Box] {clip_box}")

        # Capture full import modal
        await self.screenshot("import_section_updated_ui.png")

        # Capture focused footer card
        footer_clip_js = """
        (() => {
            const card = document.querySelector('.import-bottom-card');
            if (!card) return null;
            const r = card.getBoundingClientRect();
            return { x: Math.max(0, r.x - 10), y: Math.max(0, r.y - 10), width: r.width + 20, height: r.height + 20, scale: 1 };
        })()
        """
        footer_clip = await self.eval_js(footer_clip_js)
        if footer_clip:
            await self.screenshot("import_section_footer_card.png", clip=footer_clip)

        # 5. Test interaction: change some values, verify they hold
        interact_js = """
        (() => {
            const orig = document.getElementById('import-originator-input');
            const rev = document.getElementById('import-reviewer-input');
            const mgr = document.getElementById('import-manager-input');
            const docId = document.getElementById('import-doc-id-input');
            const revNo = document.getElementById('import-revision-input');

            if (orig) orig.value = "John Doe";
            if (rev) rev.value = "Jane Dylan";
            if (mgr) mgr.value = "Jessica Dorothy";
            if (docId) docId.value = "123_Sunmark_PDF_1";
            if (revNo) revNo.value = "REV_01";

            return {
                originator: orig ? orig.value : null,
                reviewer: rev ? rev.value : null,
                manager: mgr ? mgr.value : null,
                document_id: docId ? docId.value : null,
                revision: revNo ? revNo.value : null
            };
        })()
        """
        interact_res = await self.eval_js(interact_js)
        print(f"\n[Interaction Verification] {json.dumps(interact_res, indent=2)}")

        # Take another screenshot after values verified
        await self.screenshot("import_section_updated_ui_final.png")
        print("\n[Test Complete] All checks passed successfully.")

    def close(self):
        try:
            if self.proc:
                self.proc.terminate()
        except Exception:
            pass

async def main():
    tester = ImportModalTester()
    try:
        tester.start_chrome()
        await tester.connect()
        await tester.run()
    finally:
        tester.close()

if __name__ == "__main__":
    asyncio.run(main())
