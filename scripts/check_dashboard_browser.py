"""Exercise the synthetic CRM dashboard in preinstalled Chrome via ChromeDriver.

Uses only Python's standard library. Starts an isolated loopback dashboard and
ChromeDriver, uses a temporary browser profile and audit database, and saves
two optional screenshots of the fictional sample records.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "04-local-demo"))
from app import DATA, ReviewApp, make_server  # noqa: E402

ELEMENT_KEY = "element-6066-11e4-a52e-4f735466cecf"


class Browser:
    def __init__(self, origin):
        self.origin = origin
        self.http = build_opener(ProxyHandler({}))
        self.session_id = None

    def request(self, method, path, payload=None):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(self.origin + path, data=data, method=method,
                          headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with self.http.open(request, timeout=30) as response:
                return json.load(response)["value"]
        except HTTPError as error:
            detail = error.read().decode("utf-8", "replace")
            raise RuntimeError(f"WebDriver {method} {path}: {detail}") from error

    def command(self, method, path, payload=None):
        return self.request(method, "/session/" + self.session_id + path, payload)

    def start(self, chrome, profile):
        args = ["--headless=new", "--disable-dev-shm-usage", "--disable-background-networking",
                "--no-first-run", "--no-default-browser-check",
                "--window-size=1440,1050", "--user-data-dir=" + str(profile)]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            args.append("--no-sandbox")
        value = self.request("POST", "/session", {"capabilities": {"alwaysMatch": {
            "browserName": "chrome",
            "goog:chromeOptions": {"binary": chrome, "args": args},
            "timeouts": {"implicit": 3000, "pageLoad": 15000, "script": 10000}
        }}})
        self.session_id = value["sessionId"]
        print("Chrome version:", value["capabilities"].get("browserVersion", "unknown"))

    def close(self):
        if self.session_id:
            self.command("DELETE", "")
            self.session_id = None

    def open(self, url):
        self.command("POST", "/url", {"url": url})

    def script(self, source, *args):
        return self.command("POST", "/execute/sync", {"script": source, "args": list(args)})

    def element(self, css):
        return self.command("POST", "/element", {"using": "css selector", "value": css})[ELEMENT_KEY]

    def click(self, css):
        element = self.element(css)
        self.command("POST", "/element/" + element + "/click", {})

    def enter(self, css, value):
        element = self.element(css)
        self.command("POST", "/element/" + element + "/clear", {})
        self.command("POST", "/element/" + element + "/value", {"text": value})

    def text(self, css):
        return self.command("GET", "/element/" + self.element(css) + "/text")

    def wait_for_text(self, css, expected, timeout=10):
        """Wait for the new document and expected rendered text after navigation."""
        deadline = time.monotonic() + timeout
        last = None
        while time.monotonic() < deadline:
            try:
                last = self.script(
                    "const e=document.querySelector(arguments[0]); "
                    "return document.readyState==='complete' && e ? e.innerText : null;", css)
                if last is not None and expected in last:
                    return last
            except RuntimeError as error:
                # Navigation can temporarily invalidate the current document.
                if not any(token in str(error) for token in
                           ("stale element reference", "execution context", "target frame detached")):
                    raise
            time.sleep(0.1)
        raise AssertionError(f"Timed out waiting for {expected!r} in {css!r}; last text: {last!r}")

    def screenshot(self, directory, filename):
        if directory is None:
            return
        self.script("window.scrollTo(0, 0);")
        png = base64.b64decode(self.command("GET", "/screenshot"), validate=True)
        assert png.startswith(b"\x89PNG\r\n\x1a\n"), "Chrome did not return a PNG"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / filename).write_bytes(png)

    def width(self, pixels, height):
        self.command("POST", "/goog/cdp/execute", {
            "cmd": "Emulation.setDeviceMetricsOverride",
            "params": {"width": pixels, "height": height, "deviceScaleFactor": 1, "mobile": False}
        })


def available_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_ready(browser, process):
    for _ in range(60):
        if process.poll() is not None:
            raise RuntimeError("ChromeDriver exited before starting")
        try:
            if browser.request("GET", "/status").get("ready"):
                return
        except (URLError, OSError):
            pass
        time.sleep(0.2)
    raise RuntimeError("ChromeDriver did not become ready")


def hashes():
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in DATA.glob("*.csv")}


def layout(browser, width, columns=None):
    # Page may contain an intentional horizontal scrollbar only inside .table-wrap.
    result = browser.script("""
        const root = document.documentElement;
        const heading = document.querySelector('h1');
        const stats = document.querySelector('.stats');
        const visible = e => !!e && e.getBoundingClientRect().width > 0 &&
          e.getBoundingClientRect().height > 0 &&
          getComputedStyle(e).visibility === 'visible';
        const oversized = [...document.querySelectorAll('header, nav, main, .card, .stat, input, select, textarea, button')]
          .filter(e => !e.closest('.table-wrap') && visible(e))
          .filter(e => { const r=e.getBoundingClientRect(); return r.left < -1 || r.right > root.clientWidth + 1; })
          .map(e => e.tagName + '.' + e.className);
        return {width: innerWidth, client: root.clientWidth, scroll: root.scrollWidth,
          heading: visible(heading), oversized,
          columns: stats && getComputedStyle(stats).gridTemplateColumns.split(' ').length,
          tables: [...document.querySelectorAll('.table-wrap')].every(e => {
            const t=e.querySelector('table');
            return !!t && visible(t) && ['auto','scroll'].includes(getComputedStyle(e).overflowX);
          })};
    """)
    assert result["width"] == width, result
    assert result["scroll"] <= result["client"] + 1, result
    assert result["heading"] and result["tables"] and not result["oversized"], result
    if columns is not None:
        assert result["columns"] == columns, result
    print(f"PASS: {width}px viewport, no horizontal page overflow")


def test_workflow(browser, origin, screenshots):
    metrics = {"Source leads": "700", "CRM records retained": "733",
               "Flagged records": "311", "Repeated-email groups": "40"}
    note = "Browser test: verify the fictional source record."

    browser.width(1440, 1050)
    browser.open(origin + "/")
    actual = browser.script("""
        return Object.fromEntries([...document.querySelectorAll('.stat')].map(e =>
            [e.querySelector('span').innerText, e.querySelector('b').innerText]));
    """)
    assert actual == metrics, actual
    assert "733 matching records" in browser.text("main")
    layout(browser, 1440, columns=4)
    browser.screenshot(screenshots, "01-overview.png")

    browser.enter('input[name="q"]', "C00007")
    browser.click('form.filters button')
    browser.wait_for_text("main", "1 matching records")
    assert browser.text("tbody a") == "C00007"
    browser.click('tbody a')
    assert browser.wait_for_text("h1", "C00007").startswith("C00007")
    assert "Source trace: L0640" in browser.text("main")
    surname = browser.script("""
        const row = [...document.querySelectorAll('.compare tbody tr')]
            .find(r => r.querySelector('th').textContent.trim() === 'Last Name');
        return row && {original: row.cells[1].innerText, source: row.cells[2].innerText,
          shaded: row.classList.contains('diff')};
    """)
    assert surname == {"original": "Patei", "source": "Patel", "shaded": True}, surname
    layout(browser, 1440)
    browser.screenshot(screenshots, "02-source-detail.png")

    browser.click('select[name="decision"] option[value="verify"]')
    browser.enter('textarea[name="note"]', note)
    browser.click('form.form button')
    browser.wait_for_text(".history", note)
    assert "Needs verification" in browser.text(".history")
    browser.click('nav a[href="/audit"]')
    history = browser.wait_for_text(".history", "C00007")
    assert "C00007" in history and note in history and "Needs verification" in history
    print("PASS: filter, source comparison, review decision and history in Chrome")

    browser.width(390, 844)
    browser.open(origin + "/")
    layout(browser, 390, columns=2)
    assert browser.text(".stat b") == "700"
    browser.enter('input[name="q"]', "C00004")
    browser.click('form.filters button')
    browser.wait_for_text("main", "1 matching records")
    browser.click('tbody a')
    browser.wait_for_text("main", "Other records with this email")
    layout(browser, 390)
    browser.click('a[href="/record?id=C00522"]')
    assert browser.wait_for_text("h1", "C00522").startswith("C00522")
    layout(browser, 390)
    print("PASS: narrow viewport filter and duplicate-candidate navigation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path, help="Optional screenshot output directory")
    options = parser.parse_args()
    chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
    driver = shutil.which("chromedriver")
    if driver is None and os.environ.get("CHROMEWEBDRIVER"):
        candidate = Path(os.environ["CHROMEWEBDRIVER"]) / "chromedriver"
        driver = str(candidate) if candidate.is_file() else None
    if not chrome or not driver:
        parser.exit(1, "Preinstalled Google Chrome and ChromeDriver are required; no install attempted.\n")

    before = hashes()
    with tempfile.TemporaryDirectory(prefix="crm-browser-") as temporary:
        tmp = Path(temporary)
        app = ReviewApp(tmp / "review.sqlite3")
        with make_server(app) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            port = available_port()
            browser = Browser(f"http://127.0.0.1:{port}")
            with (tmp / "chromedriver.log").open("w+") as log:
                process = subprocess.Popen([driver, f"--port={port}"],
                                           stdout=log, stderr=subprocess.STDOUT)
                try:
                    wait_ready(browser, process)
                    browser.start(chrome, tmp / "profile")
                    test_workflow(browser, f"http://127.0.0.1:{server.server_address[1]}",
                                  options.screenshots)
                    assert len(app.history("C00007")) == 1
                    assert hashes() == before, "Source CSVs changed"
                    print("PASS: review persisted, source CSV hashes unchanged")
                except Exception:
                    log.seek(0)
                    print(log.read(), file=sys.stderr)
                    raise
                finally:
                    with contextlib.suppress(Exception):
                        browser.close()
                    if process.poll() is None:
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()
                    server.shutdown()
                    worker.join(timeout=5)


if __name__ == "__main__":
    main()
