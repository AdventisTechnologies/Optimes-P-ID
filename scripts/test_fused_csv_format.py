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
CDP_PORT = 9290
ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

class FusedCsvTester:
    def __init__(self):
        self.temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_fused_{int(time.time())}")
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
    tester = FusedCsvTester()
    try:
        tester.start_chrome()
        await tester.connect()

        print("\n🌐 Navigating to http://127.0.0.1:7500/?role=originator&doc=1033-PR-PID-061_Rev.5&page=2&open=valves&stream=fused...")
        await tester.send("Page.navigate", {"url": "http://127.0.0.1:7500/?role=originator&doc=1033-PR-PID-061_Rev.5&page=2&open=valves&stream=fused"})
        await asyncio.sleep(4)

        # Wait for state and association data to be ready
        print("⏳ Waiting for P&ID document and association data...")
        for _ in range(30):
            ready = await tester.eval("!!(window.t && window.t.associationData && window.t.associationData.associations && window.t.associationData.associations.length > 0)")
            if ready:
                print("✅ Association data ready!")
                break
            await asyncio.sleep(0.5)

        # Ensure modal is open for valves in fused stream
        await tester.eval("""
        (() => {
            if (window.openBomCategoryModal) {
                window.openBomCategoryModal("valves", "", "fused");
            }
            return true;
        })()
        """)
        await asyncio.sleep(1)

        await tester.screenshot("fused_pairs_bom_modal_view.png")

        # Click Export CSV button
        print("📥 Clicking 'Export CSV' for Fused Pairs...")
        btn_clicked = await tester.eval("""
        (() => {
            const exportBtn = document.getElementById("bom-modal-export-btn");
            if (exportBtn) {
                exportBtn.click();
                return true;
            } else if (window.exportBomModalCategoryCsv) {
                window.exportBomModalCategoryCsv();
                return true;
            }
            return false;
        })()
        """)
        print(f"Export button clicked: {btn_clicked}")
        await asyncio.sleep(1)

        # Retrieve exported CSV
        exported_csv = await tester.eval("window.__lastExportedBomCsv")
        exported_filename = await tester.eval("window.__lastExportedFilename")

        print("\n" + "="*60)
        print("EXPORTED FUSED PAIRS CSV DETAILS:")
        print(f"Filename: {exported_filename}")
        print("="*60)
        if exported_csv:
            lines = exported_csv.strip().split("\n")
            print(f"Total lines: {len(lines)}")
            print(f"Header: {lines[0]}")
            for i in range(1, min(6, len(lines))):
                print(f"Row {i}: {lines[i]}")
        else:
            print("ERROR: No CSV was captured!")
        print("="*60 + "\n")

        # Validate Header
        expected_header = "Document ID,Sheet,YOLO BALLOWN NO,OCR BALLOWN NO,YOLO EXTRATED,OCR EXTRATED,YOLO LOCATION,OCR LOCATION,Confidence YOLO,CONFIDENT OCR"
        lines = (exported_csv or "").strip().split("\n")
        assert len(lines) > 1, "CSV must have at least header + 1 row"
        assert lines[0] == expected_header, f"Header mismatch!\nExpected: {expected_header}\nGot: {lines[0]}"

        # Validate first data row columns
        import csv
        import io
        reader = csv.reader(io.StringIO(exported_csv))
        rows = list(reader)
        header = rows[0]
        first_row = rows[1]
        print(f"Parsed Header: {header}")
        print(f"Parsed First Row: {first_row}")

        assert len(first_row) == 10, f"Expected 10 columns, got {len(first_row)}"
        assert first_row[0] == "1033-PR-PID-061_Rev.5", f"Expected docId 1033-PR-PID-061_Rev.5, got {first_row[0]}"
        assert first_row[1] == "2", f"Expected sheet 2, got {first_row[1]}"
        assert first_row[2].startswith("#"), f"Expected YOLO BALLOWN NO to start with '#', got {first_row[2]}"
        assert first_row[3].startswith("#"), f"Expected OCR BALLOWN NO to start with '#', got {first_row[3]}"
        assert first_row[4] == "VALVE", f"Expected YOLO EXTRATED == 'VALVE', got {first_row[4]}"
        assert len(first_row[5]) > 0, f"Expected non-empty OCR EXTRATED, got {first_row[5]}"
        assert first_row[6].startswith("(") and first_row[6].endswith(")"), f"Expected YOLO LOCATION (x, y), got {first_row[6]}"
        assert first_row[7].startswith("(") and first_row[7].endswith(")"), f"Expected OCR LOCATION (x, y), got {first_row[7]}"
        assert first_row[8].endswith("%"), f"Expected Confidence YOLO to end with '%', got {first_row[8]}"
        assert first_row[9].endswith("%"), f"Expected CONFIDENT OCR to end with '%', got {first_row[9]}"

        print("✅ ALL FUSED PAIRS CSV VALIDATIONS PASSED!")

        # Also test non-fused stream (e.g. YOLO) to ensure backward compatibility
        print("\n🔍 Switching to YOLO Symbols tab to test standard stream export...")
        await tester.eval("""
        (() => {
            const tab = document.getElementById("modal-tab-yolo");
            if (tab) tab.click();
            return true;
        })()
        """)
        await asyncio.sleep(1)

        await tester.eval("""
        (() => {
            const exportBtn = document.getElementById("bom-modal-export-btn");
            if (exportBtn) exportBtn.click();
            return true;
        })()
        """)
        await asyncio.sleep(1)

        yolo_csv = await tester.eval("window.__lastExportedBomCsv")
        yolo_lines = (yolo_csv or "").strip().split("\n")
        print(f"Standard BOM stream header: {yolo_lines[0]}")
        assert yolo_lines[0] == "Document ID,Sheet,#,Stream,Category,Diameter/Tag,Coordinates,Confidence", "Standard BOM header mismatch!"
        print("✅ STANDARD BOM STREAM COMPATIBILITY VERIFIED!")

    finally:
        tester.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
