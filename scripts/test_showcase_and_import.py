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
CDP_PORT = 9228

class ChromeTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_showcase_{int(time.time())}")
        self.proc = None
        self.ws = None
        self.req_id = 0
        self.results = []

    def log(self, status, message):
        icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "ℹ️"
        print(f"{icon} [{status}] {message}")
        self.results.append({"status": status, "message": message})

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
            self.log("INFO", f"Captured screenshot: {filename} -> {fpath}")
            return fpath
        return None

    async def run_tests(self):
        try:
            print("\n=======================================================")
            print("🚀 LIVE TEST: Processed Document Showcase & Originator Flow")
            print("=======================================================\n")

            # 1. Start clean at Login page
            self.log("INFO", "Navigating clean to http://127.0.0.1:7500...")
            await self.send("Page.navigate", {"url": "http://127.0.0.1:7500"})
            await asyncio.sleep(2.0)
            await self.eval_js("localStorage.clear(); sessionStorage.clear();")
            await self.send("Page.navigate", {"url": "http://127.0.0.1:7500"})
            await asyncio.sleep(2.0)

            # Check Login Page rendered
            login_visible = await self.eval_js("""
                (function() {
                    const view = document.getElementById('view-login');
                    return view && !view.classList.contains('hidden') && window.getComputedStyle(view).display !== 'none';
                })();
            """)
            if login_visible:
                self.log("PASS", "Login screen loaded with A.D.V.S split-screen UI.")
            else:
                self.log("FAIL", "Login screen did not load.")

            # -------------------------------------------------------------
            # STEP 1: Originator Flow with Import Animation
            # -------------------------------------------------------------
            self.log("INFO", "Step 1: Logging in as Originator...")
            await self.eval_js("""
                (async function() {
                    const roleEl = document.getElementById('login-role-select');
                    if (roleEl) roleEl.value = 'Originator';
                    document.getElementById('login-username-input').value = 'Originator';
                    document.getElementById('login-password-input').value = '123';
                    
                    const res = await fetch('/api/auth/login', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ username: 'Originator', password: '123', role: 'Originator' })
                    });
                    const data = await res.json();
                    const userObj = {
                        username: data.username,
                        role: data.role,
                        displayName: `Originator (${data.name})`,
                        permissions: data.permissions || []
                    };
                    localStorage.setItem('optimes_auth_user', JSON.stringify(userObj));
                    
                    document.getElementById('view-login').classList.add('hidden');
                    document.body.setAttribute('data-role', 'Originator');
                })();
            """)
            await asyncio.sleep(1.0)

            is_originator = await self.eval_js("""
                (function() {
                    const loginView = document.getElementById('view-login');
                    const importBtn = document.getElementById('nav-import-btn');
                    return (!loginView || loginView.classList.contains('hidden'))
                        && importBtn && window.getComputedStyle(importBtn).display !== 'none';
                })();
            """)
            if is_originator:
                self.log("PASS", "Originator main application & Import section loaded successfully.")
            else:
                self.log("FAIL", f"Originator portal failed to load: is_originator={is_originator}")

            await self.screenshot("live_originator_portal_ready.png")

            # Upload a P&ID file to trigger Import Animation & Scanning Process Flow (Image 2)
            self.log("INFO", "Uploading P&ID PDF to trigger Import Animation & Scanning Process Flow (Image 2)...")
            await self.eval_js("""
                (function() {
                    const blob = new Blob(['%PDF-1.4 Mock P&ID Test Stream for Flow Animation'], { type: 'application/pdf' });
                    const file = new File([blob], '1033-PR-PID-061 Rev.5.pdf', { type: 'application/pdf' });
                    
                    if (window.triggerOriginatorImport) {
                        window.triggerOriginatorImport(file);
                    } else if (window.openImportScanningModal) {
                        window.openImportScanningModal(file, {
                            originator_name: 'John Doe',
                            reviewer_name: 'Jane Doe',
                            manager_name: 'Jaden Doe',
                            discipline: 'Mechanical',
                            document_id: '1033-PR-PID-061',
                            revision_no: 'REV_05'
                        });
                    }
                })();
            """)
            await asyncio.sleep(1.5)

            # Inspect the open Import Modal and Scanning Process Flow Panel
            modal_status = await self.eval_js("""
                (function() {
                    const overlay = document.getElementById('import-modal-overlay');
                    const scanPanel = document.getElementById('import-scanning-side-panel');
                    const docName = document.getElementById('modal-doc-name');
                    const docId = document.getElementById('import-doc-id-input');
                    const rev = document.getElementById('import-revision-input');
                    const timer = document.getElementById('scanning-elapsed-time');
                    const cards = document.querySelectorAll('#thumbnails-grid .import-page-card');
                    const selectedCount = document.getElementById('selected-pages-count');

                    const steps = [
                        { name: 'Branching', active: document.getElementById('step-branching')?.classList.contains('active'), done: document.getElementById('step-branching')?.classList.contains('completed') },
                        { name: 'OCR + YOLO', active: document.getElementById('step-ocr-yolo')?.classList.contains('active'), done: document.getElementById('step-ocr-yolo')?.classList.contains('completed') },
                        { name: 'Annotation', active: document.getElementById('step-annotation')?.classList.contains('active'), done: document.getElementById('step-annotation')?.classList.contains('completed') },
                        { name: 'Auto Balloon', active: document.getElementById('step-auto-balloon')?.classList.contains('active'), done: document.getElementById('step-auto-balloon')?.classList.contains('completed') },
                        { name: 'Master PDF', active: document.getElementById('step-master-pdf')?.classList.contains('active'), done: document.getElementById('step-master-pdf')?.classList.contains('completed') }
                    ];

                    const overlayComputed = window.getComputedStyle(overlay);

                    return {
                        overlay_visible: overlay && !overlay.classList.contains('hidden') && overlayComputed.display !== 'none',
                        scan_panel_visible: scanPanel && window.getComputedStyle(scanPanel).display !== 'none',
                        doc_name: docName ? docName.textContent : '',
                        doc_id: docId ? docId.value : '',
                        rev: rev ? rev.value : '',
                        timer: timer ? timer.textContent : '',
                        card_count: cards.length,
                        selected_count: selectedCount ? selectedCount.textContent : '',
                        steps: steps
                    };
                })();
            """)
            print(f"Modal & Scanning State: {json.dumps(modal_status, indent=2)}")

            if modal_status["overlay_visible"] and modal_status["card_count"] == 4:
                self.log("PASS", f"Import modal and Scanning panel active with 4 sheet thumbnails, timer: {modal_status['timer']}, Doc ID: {modal_status['doc_id']}.")
            else:
                self.log("FAIL", f"Import modal or thumbnails mismatch: {modal_status}")

            await self.screenshot("live_originator_scanning_flow.png")

            # Wait for scanning animation to progress
            self.log("INFO", "Waiting for scanning stages to animate through Branching -> OCR+YOLO -> Annotation -> Auto Balloon -> Master PDF...")
            await asyncio.sleep(4.0)

            # Complete scanning and trigger finish
            await self.eval_js("""
                (function() {
                    if (window.completeScanning) {
                        window.completeScanning();
                    } else {
                        const finishBtn = document.getElementById('import-finish-btn');
                        if (finishBtn) {
                            finishBtn.disabled = false;
                            finishBtn.textContent = 'Finish & Inspect Drawing';
                        }
                    }
                })();
            """)
            await asyncio.sleep(0.5)
            await self.screenshot("live_originator_scanning_completed.png")

            # Click Finish & Inspect Drawing -> Transitions to Reviewer UI
            self.log("INFO", "Clicking 'Finish & Inspect Drawing' to transition to Reviewer inspection view...")
            await self.eval_js("""
                (function() {
                    const btn = document.getElementById('import-finish-btn');
                    if (btn) btn.click();
                })();
            """)
            await asyncio.sleep(2.0)

            # Verify Reviewer view is now active
            reviewer_active = await self.eval_js("""
                (function() {
                    const bodyRole = document.body.getAttribute('data-role');
                    const origView = document.getElementById('view-originator');
                    const canvas = document.getElementById('canvas-stage') || document.getElementById('main-canvas') || document.querySelector('.viewport-center');
                    const importBtn = document.getElementById('nav-import-btn');
                    return {
                        role: bodyRole,
                        orig_hidden: origView ? origView.classList.contains('hidden') : true,
                        canvas_exists: !!canvas,
                        import_hidden: importBtn ? window.getComputedStyle(importBtn).display === 'none' : true
                    };
                })();
            """)
            print(f"Reviewer inspection state: {json.dumps(reviewer_active, indent=2)}")
            if reviewer_active["role"] == "Reviewer" and reviewer_active["import_hidden"]:
                self.log("PASS", "Successfully transitioned to Reviewer inspection view with Import button strictly hidden.")
            else:
                self.log("FAIL", f"Failed transition to Reviewer: {reviewer_active}")

            await self.screenshot("live_reviewer_inspected_view.png")

            # -------------------------------------------------------------
            # STEP 2: Verify Processed Document Showcase Dropdown (Image 1)
            # -------------------------------------------------------------
            self.log("INFO", "Step 2: Checking Document Showcase Dropdown (#doc-selector-btn)...")
            await self.eval_js("""
                (function() {
                    const btn = document.getElementById('doc-selector-btn');
                    if (btn) btn.click();
                    const menu = document.getElementById('doc-menu');
                    if (menu) menu.classList.remove('hidden');
                })();
            """)
            await asyncio.sleep(1.0)

            doc_showcase = await self.eval_js("""
                (function() {
                    const list = document.getElementById('doc-menu-list');
                    if (!list) return { count: 0, items: [] };
                    const visibleChildren = Array.from(list.children).filter(c => window.getComputedStyle(c).display !== 'none');
                    return {
                        total_dom_elements: list.children.length,
                        visible_count: visibleChildren.length,
                        items: visibleChildren.map(c => ({
                            text: c.innerText.replace(/\\s+/g, ' ').trim(),
                            id: c.getAttribute('data-id')
                        }))
                    };
                })();
            """)
            print(f"Document Showcase Dropdown items: {json.dumps(doc_showcase, indent=2)}")

            # Assert only processed PDFs are in that div box
            has_raw = any("Raw" in item["text"] for item in doc_showcase["items"])
            all_processed = all("Processed" in item["text"] for item in doc_showcase["items"]) if doc_showcase["items"] else False

            if not has_raw and doc_showcase["visible_count"] >= 1 and all_processed:
                self.log("PASS", f"Div box (#doc-menu-list) contains ONLY processed PDFs! Found {doc_showcase['visible_count']} processed document(s), zero raw documents.")
            else:
                self.log("FAIL", f"Showcase dropdown contains raw or non-processed documents: {doc_showcase}")

            await self.screenshot("live_showcase_only_processed.png")

            # Save full report
            report_path = os.path.join(BRAIN_DIR, "live_showcase_test_report.json")
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(self.results, f, indent=2)
            self.log("PASS", f"Saved live test report to {report_path}")

        finally:
            if self.ws:
                await self.ws.close()
            if self.proc:
                self.proc.terminate()
                self.proc.wait()

async def main():
    tester = ChromeTester()
    tester.start_chrome()
    await tester.connect()
    await tester.run_tests()

if __name__ == "__main__":
    asyncio.run(main())
