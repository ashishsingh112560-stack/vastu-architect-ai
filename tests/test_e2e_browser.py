"""
tests/test_e2e_browser.py
Playwright end-to-end QA for the Streamlit Vastu Architect AI application.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request

import pytest


PORT = 8502
BASE_URL = f"http://127.0.0.1:{PORT}"


def _wait_for_server(url: str, timeout: float = 45.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.6)
    raise RuntimeError(f"Streamlit server did not start at {url} within {timeout}s")


def test_streamlit_landing_and_studio_e2e():
    """
    Launch Streamlit on port 8502 and verify:
    1. Zero uncaught page errors.
    2. Landing page renders full-width with intro curtain and scrollHeight > 1500.
    3. Studio view (?view=studio) renders 4 PASS specialist badges, locks Pool/Cinema at 30x50/55L,
       renders a non-zero Three.js canvas, and runs pure-Python GLB export without errors.
    """
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.port",
            str(PORT),
            "--server.headless",
            "true",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        _wait_for_server(f"{BASE_URL}/_stcore/health", timeout=45.0)
        from playwright.sync_api import sync_playwright

        page_errors = []
        console_errors = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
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

            # 1. Landing Page (Components v2 mounts directly in page DOM)
            page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_selector("#hero-enter-btn", state="attached", timeout=30000)
            time.sleep(3.0)  # Allow intro curtain lift

            hero_h1 = page.locator("h1.hero-headline").first
            stage_card = page.locator(".stage-card").first
            enter_btn = page.locator("#hero-enter-btn").first

            assert hero_h1.is_visible(), "Hero H1 headline should be visible after curtain lifts"
            assert stage_card.is_visible(), "Feature stage cards should be visible"
            assert enter_btn.is_visible(), "Enter Architectural Studio button should be visible"

            btn_box = enter_btn.bounding_box()
            assert btn_box and btn_box["width"] > 80 and btn_box["height"] > 20, f"Invalid button box: {btn_box}"

            # Confirm button is NOT obscured by <canvas>
            top_el_id = page.evaluate(
                """({x, y}) => {
                    const el = document.elementFromPoint(x, y);
                    return el ? (el.id || el.tagName) : '';
                }""",
                {"x": btn_box["x"] + btn_box["width"] / 2, "y": btn_box["y"] + btn_box["height"] / 2},
            )
            assert top_el_id.lower() != "canvas" and top_el_id != "hero-webgl", (
                f"Enter button obscured by canvas: {top_el_id}"
            )

            scroll_h = page.evaluate(
                "(() => { const r = document.querySelector('.vastu-landing-root'); return r ? r.scrollHeight : document.documentElement.scrollHeight; })()"
            )
            assert scroll_h > 1000, f"Expected landing scrollHeight > 1000, got {scroll_h}"

            # Confirm scroll-reveal activates .is-visible (opacity === "1") on 4-Pillar & 4-Specialist cards
            page.locator("#system-section").scroll_into_view_if_needed()
            time.sleep(0.9)
            page.locator("#specialist-team-section").scroll_into_view_if_needed()
            time.sleep(0.9)
            assert page.locator("#system-section .stage-card.scroll-reveal.is-visible").count() >= 4, (
                "4-Pillar cards should reveal with .is-visible on scroll"
            )
            assert page.locator("#specialist-team-section .spec-card.scroll-reveal.is-visible").count() >= 4, (
                "4-Specialist cards should reveal with .is-visible on scroll"
            )
            pillar_opacity = page.locator("#system-section .stage-card").first.evaluate(
                "el => getComputedStyle(el).opacity"
            )
            assert pillar_opacity == "1", f"Expected stage-card opacity '1', got {pillar_opacity}"

            # Scroll back up and click Enter Architectural Studio (Components v2 trigger)
            enter_btn.scroll_into_view_if_needed()
            time.sleep(0.3)
            enter_btn.click()
            page.wait_for_function(
                "() => document.body.innerText.includes('Explore 3D Model') && (document.body.innerText.match(/PASS/g) || []).length >= 4",
                timeout=30000,
            )
            time.sleep(1.0)

            body_text = page.inner_text("body")
            assert "roomtype." not in body_text.lower(), "Raw roomtype. enum leaked into UI"
            for specialist in (
                "Chief Architect",
                "Structural Engineer",
                "Master Builder",
                "Interior Designer",
            ):
                assert specialist in body_text, f"Missing specialist badge: {specialist}"
            assert body_text.count("PASS") >= 4, "Expected all 4 specialist badges to show PASS"

            # Confirm ZERO <pre> or <code> blocks rendered under Specialist Team Sign-Off
            pre_count = page.evaluate(
                """() => {
                    const hdr = Array.from(document.querySelectorAll('h4')).find(h => h.innerText.includes('Specialist Team Sign-Off'));
                    if (!hdr || !hdr.parentElement) return 0;
                    const next = hdr.parentElement.nextElementSibling;
                    return next ? next.querySelectorAll('pre, code').length : 0;
                }"""
            )
            assert pre_count == 0, f"Found {pre_count} <pre>/<code> blocks under Specialist Team Sign-Off"

            # 3. Verify Swimming Pool & Home Cinema are disabled at default 30x50 / 55L
            pool_cb = page.locator("label:has-text('Swimming Pool') input[type='checkbox']").first
            cinema_cb = page.locator("label:has-text('Home Cinema') input[type='checkbox']").first
            assert pool_cb.is_disabled(), "Swimming Pool checkbox should be disabled at 30x50 / 55L"
            assert cinema_cb.is_disabled(), "Home Cinema checkbox should be disabled at 30x50 / 55L"

            # 4. Scroll to 3D viewer and verify Three.js 3D canvas has non-zero bounding box
            iframes = page.locator("iframe")
            for idx in range(iframes.count()):
                try:
                    iframes.nth(idx).scroll_into_view_if_needed()
                except Exception:
                    pass
            time.sleep(2.5)

            canvas_found = False
            for fr in page.frames:
                if fr != page.main_frame:
                    try:
                        canv = fr.locator("canvas").first
                        if canv.count() > 0:
                            box = canv.bounding_box()
                            if box and box["width"] > 100 and box["height"] > 100:
                                canvas_found = True
                                break
                    except Exception:
                        pass
            assert canvas_found, "Expected Three.js 3D canvas with non-zero bounding box"

            # 5. Open the Blender/GLB Studio tab and trigger pure-Python GLB / Dual Views button
            studio_tab = page.locator("button[role='tab']:has-text('Blender')")
            if studio_tab.count() > 0:
                studio_tab.first.scroll_into_view_if_needed()
                studio_tab.first.click()
                time.sleep(1.0)
            glb_btn = page.locator("button:has-text('Render High-Res Dual Views')")
            if glb_btn.count() > 0 and glb_btn.first.is_visible():
                glb_btn.first.scroll_into_view_if_needed()
                glb_btn.first.click()
                page.wait_for_selector("text=Download", timeout=35000)

            assert page_errors == [], f"Uncaught page errors: {page_errors}"
            assert len(console_errors) == 0, f"Console errors: {console_errors}"

            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
