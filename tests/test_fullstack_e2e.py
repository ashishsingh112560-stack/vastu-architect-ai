"""
tests/test_fullstack_e2e.py
Full-stack Playwright E2E test launching FastAPI (:8000) + Next.js (:3000).
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright


API_URL = "http://127.0.0.1:8000/api/health"
WEB_URL = "http://127.0.0.1:3000"


def _wait_for_http(url: str, timeout: float = 45.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError(f"Service did not start at {url} within {timeout}s")


def test_fullstack_landing_studio_and_glb_export():
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    web_dir = os.path.join(repo_root, "web_app")

    api_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.server:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=repo_root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    web_proc = subprocess.Popen(
        "npm run start",
        cwd=web_dir,
        shell=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        _wait_for_http(API_URL, timeout=45.0)
        _wait_for_http(WEB_URL, timeout=45.0)

        page_errors = []
        console_errors = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page = context.new_page()

            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text)
                if msg.type == "error"
                and "favicon" not in msg.text.lower()
                and "font" not in msg.text.lower()
                else None,
            )

            # 1. Native Landing Page (/)
            page.goto(WEB_URL, wait_until="domcontentloaded", timeout=30000)
            time.sleep(2.5)  # Allow intro curtain lift
            scroll_h = page.evaluate("document.documentElement.scrollHeight")
            assert scroll_h > 1200, f"Expected full landing scrollHeight > 1200, got {scroll_h}"

            # Navigate to /studio via link
            page.locator("a[href='/studio']").first.click()
            page.wait_for_url("**/studio", timeout=15000)
            page.wait_for_selector("text=FASTAPI ONLINE", timeout=20000)
            page.wait_for_selector("text=Chief Architect", timeout=15000)
            time.sleep(1.5)

            body_text = page.inner_text("body")
            assert body_text.count("PASS") >= 4, "Expected all 4 specialist badges to show PASS"

            # 2. Verify Pool & Cinema checkboxes are disabled at 30x50 / 55L
            pool_cb = page.locator("label:has-text('Swimming Pool') input[type='checkbox']").first
            cinema_cb = page.locator("label:has-text('Home Cinema') input[type='checkbox']").first
            assert pool_cb.is_disabled(), "Swimming Pool should be disabled at 30x50 / 55L"
            assert cinema_cb.is_disabled(), "Home Cinema should be disabled at 30x50 / 55L"

            # 3. Floor switching (2F) and clicking a room in Window 1 SVG
            page.locator("button:has-text('2F')").first.click()
            time.sleep(0.5)
            page.locator("svg g").first.click()
            time.sleep(0.5)

            # 4. Verify Export Center GLB download from /api/export/glb
            page.locator("button:has-text('Export Center')").first.click()
            with page.expect_download(timeout=25000) as dl_info:
                page.locator("button:has-text('Download GLB')").first.click()
            dl = dl_info.value
            dl_path = dl.path()
            assert dl_path is not None and os.path.getsize(dl_path) > 100
            with open(dl_path, "rb") as f:
                assert f.read(4) == b"glTF"

            assert page_errors == [], f"Uncaught page errors: {page_errors}"
            assert len(console_errors) == 0, f"Console errors: {console_errors}"
            browser.close()
    finally:
        api_proc.terminate()
        web_proc.terminate()
        for pr in (api_proc, web_proc):
            try:
                pr.wait(timeout=5)
            except Exception:
                pr.kill()
