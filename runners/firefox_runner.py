#!/usr/bin/env python3
import base64
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from runners._harness import HARNESS_JS


def _browser_version(browser, fallback: str) -> str:
    version = getattr(browser, "version", None)
    if callable(version):
        version = version()
    return str(version) if version else fallback


def run_firefox(wasm_path: str, export_name: str, args: list = None,
                timeout_s: int = 5, browser=None, return_type: str = None) -> dict:
    """Run one module in Firefox."""
    path = Path(wasm_path)
    wasm_b64 = base64.b64encode(path.read_bytes()).decode()
    args = args or []
    owned = browser is None
    page = None
    pw = None
    runtime_version = "spidermonkey"

    start = time.perf_counter()
    try:
        if owned:
            pw = sync_playwright().start()
            browser = pw.firefox.launch()

        runtime_version = _browser_version(browser, "spidermonkey")
        page = browser.new_page()
        page.set_default_timeout(max(1, timeout_s) * 1000)
        result = page.evaluate(HARNESS_JS, [wasm_b64, export_name, args, return_type])

        try:
            page.close()
        except Exception:
            pass
        page = None

        if owned and browser is not None:
            try:
                browser.close()
            except Exception:
                pass
            browser = None
        if owned and pw is not None:
            try:
                pw.stop()
            except Exception:
                pass
            pw = None

        dur = int((time.perf_counter() - start) * 1000)
        return {
            "runtime": "firefox",
            "runtime_version": runtime_version,
            "wasm_path": wasm_path,
            "status": result["status"],
            "exit_code": 0 if result["status"] == "ok" else 1,
            "duration_ms": dur,
            "stdout": result["stdout"],
            "stderr": result["stderr"],
            "function_return": result.get("function_return"),
        }
    except Exception as e:
        if page is not None:
            try:
                page.close()
            except Exception:
                pass
        if owned and browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        if owned and pw is not None:
            try:
                pw.stop()
            except Exception:
                pass
        dur = int((time.perf_counter() - start) * 1000)
        return {
            "runtime": "firefox",
            "runtime_version": runtime_version,
            "wasm_path": wasm_path,
            "status": "error",
            "exit_code": None,
            "duration_ms": dur,
            "stdout": "",
            "stderr": str(e),
            "function_return": None,
        }
