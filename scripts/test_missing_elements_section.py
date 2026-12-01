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
CDP_PORT = 9292
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

class MissingElementsTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_missing_{int(time.time())}")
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

async def main():
    tester = MissingElementsTester()
    try:
        tester.start_chrome()
        await tester.connect()

        url = "http://127.0.0.1:7500/?role=originator&doc=1033-PR-PID-061_Rev.5&page=2&module=bom"
        print(f"\n🌐 Navigating to {url}...")
        await tester.send("Page.navigate", {"url": url})
        await asyncio.sleep(4)

        # Wait for state and association data to be ready
        print("⏳ Waiting for P&ID document and BOM data...")
        for _ in range(30):
            ready = await tester.eval("!!(window.t && window.t.associationData && window.t.associationData.associations && window.t.associationData.associations.length > 0)")
            if ready:
                print("✅ P&ID data and associations loaded!")
                break
            await asyncio.sleep(0.5)

        # Verify the Bill of Material module is active
        await tester.eval("""
        (() => {
            if (window.OptimesApp && window.OptimesApp.switchModule) {
                window.OptimesApp.switchModule("bom");
            } else {
                const btn = document.getElementById("module-opt-bom") || document.querySelector('[data-module="bom"]');
                if (btn) btn.click();
            }
        })()
        """)
        await asyncio.sleep(1)

        # Verify DOM structure: #bom-section-missing is directly below #bom-section-fused
        section_check = await tester.eval("""
        (() => {
            const secFused = document.getElementById("bom-section-fused");
            const secMissing = document.getElementById("bom-section-missing");
            const badgeCount = document.getElementById("bom-count-missing-all");
            const itemsList = document.getElementById("bom-missing-items-list");
            const listRows = itemsList ? itemsList.querySelectorAll(".bom-missing-item-row") : [];

            let isBelow = false;
            if (secFused && secMissing && secFused.nextElementSibling === secMissing) {
                isBelow = true;
            }

            return {
                hasFused: !!secFused,
                hasMissing: !!secMissing,
                isDirectlyBelow: isBelow,
                badgeCount: badgeCount ? badgeCount.textContent.trim() : null,
                renderedRowsCount: listRows.length,
                firstRowText: listRows.length > 0 ? listRows[0].textContent.replace(/\\s+/g, ' ').trim() : null
            };
        })()
        """)

        print("\n" + "="*60)
        print("MISSING ELEMENTS SECTION CHECK IN SIDEBAR:")
        print(f"Has Fused Section: {section_check.get('hasFused')}")
        print(f"Has Missing Section: {section_check.get('hasMissing')}")
        print(f"Is Directly Below Fused Section: {section_check.get('isDirectlyBelow')}")
        print(f"Badge Count: {section_check.get('badgeCount')}")
        print(f"Rendered Rows in List: {section_check.get('renderedRowsCount')}")
        print(f"First Missing Row: {section_check.get('firstRowText')}")
        print("="*60 + "\n")

        assert section_check.get("hasMissing"), "Missing elements section #bom-section-missing must exist"
        assert section_check.get("isDirectlyBelow"), "Missing section must be placed directly down to fused-pair div"
        missing_count = int(section_check.get("badgeCount", 0))
        assert missing_count > 0, f"Expected positive unmapped count, got {missing_count}"
        assert section_check.get("renderedRowsCount") == missing_count, f"Expected {missing_count} rendered rows in list, got {section_check.get('renderedRowsCount')}"

        # Take screenshot of the sidebar with both Fused and Missing sections
        await tester.screenshot("bom_sidebar_missing_elements_section.png")

        # Test clicking an item in the missing list to ensure canvas interaction
        print("🔍 Testing click interaction on missing element row #1889...")
        click_res = await tester.eval("""
        (() => {
            const firstRow = document.querySelector("#bom-missing-items-list .bom-missing-item-row");
            if (firstRow) {
                firstRow.click();
                return {
                    clickedId: firstRow.getAttribute("data-id"),
                    hasSelectedClass: firstRow.classList.contains("selected")
                };
            }
            return null;
        })()
        """)
        print(f"Clicked row result: {click_res}")
        assert click_res and click_res.get("hasSelectedClass"), "Row must be selected on click"

        # Test opening the Modal for Missing Elements
        print("\n🔍 Testing opening BOM Category Modal for Missing Elements...")
        await tester.eval("""
        (() => {
            const btn = document.getElementById("bom-missing-view-modal-btn") || document.getElementById("bom-cat-missing-all");
            if (btn) btn.click();
        })()
        """)
        await asyncio.sleep(1)

        modal_check = await tester.eval("""
        (() => {
            const modal = document.getElementById("bom-category-modal");
            const isVisible = modal && !modal.classList.contains("hidden");
            const title = document.getElementById("bom-modal-title") ? document.getElementById("bom-modal-title").textContent : "";
            const countBadge = document.getElementById("bom-modal-count-badge") ? document.getElementById("bom-modal-count-badge").textContent : "";
            const rows = document.querySelectorAll("#bom-modal-table-body .bom-modal-row");
            const firstRow = rows.length > 0 ? rows[0].textContent.replace(/\\s+/g, ' ').trim() : "";
            const tabMissing = document.getElementById("modal-tab-missing");
            const badgeMissing = document.getElementById("modal-badge-missing");

            return {
                isVisible,
                title,
                countBadge,
                totalRows: rows.length,
                firstRow,
                hasMissingTab: !!tabMissing,
                tabMissingActive: tabMissing ? tabMissing.classList.contains("active") : false,
                badgeMissingText: badgeMissing ? badgeMissing.textContent.trim() : ""
            };
        })()
        """)

        print("\n" + "="*60)
        print("MISSING ELEMENTS MODAL TABLE CHECK:")
        print(f"Modal Visible: {modal_check.get('isVisible')}")
        print(f"Modal Title: {modal_check.get('title')}")
        print(f"Modal Count Badge: {modal_check.get('countBadge')}")
        print(f"Total Table Rows: {modal_check.get('totalRows')}")
        print(f"First Table Row: {modal_check.get('firstRow')}")
        print(f"Has Missing Tab in Modal: {modal_check.get('hasMissingTab')}")
        print(f"Missing Tab Active: {modal_check.get('tabMissingActive')}")
        print(f"Missing Tab Badge: {modal_check.get('badgeMissingText')}")
        print("="*60 + "\n")

        assert modal_check.get("isVisible"), "BOM modal must be visible"
        assert modal_check.get("totalRows") == missing_count, f"Expected {missing_count} table rows, got {modal_check.get('totalRows')}"
        assert modal_check.get("tabMissingActive"), "Missing tab must be active in modal"
        assert int(modal_check.get("badgeMissingText", 0)) == missing_count, f"Expected badge {missing_count}, got {modal_check.get('badgeMissingText')}"

        await tester.screenshot("bom_modal_missing_elements_table.png")

        # Test CSV export for missing elements
        print("📥 Testing CSV export from Missing Elements modal...")
        await tester.eval("""
        (() => {
            const exportBtn = document.getElementById("bom-modal-export-btn");
            if (exportBtn) exportBtn.click();
        })()
        """)
        await asyncio.sleep(1)

        exported_csv = await tester.eval("window.__lastExportedBomCsv")
        if exported_csv:
            csv_lines = exported_csv.strip().split("\n")
            print(f"Exported Missing Elements CSV Header: {csv_lines[0]}")
            print(f"Total CSV lines (including header): {len(csv_lines)}")
            assert len(csv_lines) == missing_count + 1, f"Expected {missing_count + 1} lines (header + {missing_count} rows), got {len(csv_lines)}"
            assert "YOLO BALLOWN NO" in csv_lines[0], "Header must contain YOLO BALLOWN NO"
            assert "MISSING_TAG" in csv_lines[1], "First row must identify MISSING_TAG"
            print("✅ CSV Export for Missing Elements verified!")

        print("\n🎉 ALL TESTS FOR MISSING ELEMENTS SECTION PASSED SUCCESSFULLY!")

    finally:
        tester.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
