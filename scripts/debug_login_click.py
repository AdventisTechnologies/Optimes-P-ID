import asyncio
import json
import os
import subprocess
import tempfile
import time
import requests
import websockets

temp_dir = os.path.join(tempfile.gettempdir(), f"cdp_debug_{int(time.time())}")
chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
cmd = [
    chrome_path, "--headless=new", "--disable-gpu", "--no-sandbox",
    "--remote-debugging-port=9224", f"--user-data-dir={temp_dir}",
    "http://127.0.0.1:7500/?role=login"
]
proc = subprocess.Popen(cmd)
time.sleep(2)

async def run():
    r = requests.get("http://127.0.0.1:9224/json").json()
    ws_url = r[0]["webSocketDebuggerUrl"]
    async with websockets.connect(ws_url) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Console.enable"}))
        await ws.send(json.dumps({"id": 2, "method": "Runtime.enable"}))
        await ws.send(json.dumps({"id": 3, "method": "Page.enable"}))

        # Check document ready and click
        js = """
            (() => {
                const btn = document.getElementById('login-submit-btn');
                const form = document.getElementById('advs-login-form');
                const user = document.getElementById('login-username-input');
                const pass = document.getElementById('login-password-input');
                const role = document.getElementById('login-role-select');
                console.log('DOM check:', { hasBtn: !!btn, hasForm: !!form, userVal: user?.value });
                btn.click();
            })()
        """
        await ws.send(json.dumps({"id": 4, "method": "Runtime.evaluate", "params": {"expression": js}}))

        t_end = time.time() + 4
        while time.time() < t_end:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
                msg = json.loads(raw)
                if msg.get("method") == "Runtime.consoleAPICalled":
                    args = msg.get("params", {}).get("args", [])
                    print("CONSOLE LOG:", [a.get("value") for a in args])
                elif msg.get("method") == "Runtime.exceptionThrown":
                    print("JS EXCEPTION:", msg.get("params", {}).get("exceptionDetails"))
            except asyncio.TimeoutError:
                pass

        # Now check visibility of originator
        chk_js = """
            (() => {
                const orig = document.getElementById('view-originator');
                const login = document.getElementById('view-login');
                return {
                    origDisplay: window.getComputedStyle(orig).display,
                    loginDisplay: window.getComputedStyle(login).display,
                    user: localStorage.getItem('optimes_auth_user')
                };
            })()
        """
        await ws.send(json.dumps({"id": 5, "method": "Runtime.evaluate", "params": {"expression": chk_js, "returnByValue": True}}))
        raw = await ws.recv()
        print("Final DOM state:", json.loads(raw))

try:
    asyncio.run(run())
finally:
    proc.terminate()
    proc.wait()

