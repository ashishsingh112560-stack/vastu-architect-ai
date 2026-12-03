"""
landing_showcase.py
Native Streamlit Components v2 Full-Screen Architectural Showcase for Vastu Architect AI.
Mounts directly in the page DOM (no sandboxed iframe, no window.top.location, no window.parent).
- Warm Architectural Vellum palette (#EAE0C8, #F6F1E3, #1E1B18, #4A4339, #B84A27, #B58225)
- Stage 1: Full-screen SVG Vastu Mandala Intro Curtain (auto-lifts at ~2.0s + Skip Intro)
- Stage 2-4: Sticky Nav, Hero, Three.js Pavilion (z-index: 0), 4-Core System, 4-Specialist Team & Quick-Launch Portal (z-index: 10)
"""

from __future__ import annotations
from typing import Any, Dict, Optional
import streamlit as st


_LANDING_CSS = """
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Syne:wght@700;800&family=Playfair+Display:wght@700;800&display=swap');

:root {
    --vellum-bg: #EAE0C8;
    --vellum-card: #F6F1E3;
    --ink: #1E1B18;
    --slate: #4A4339;
    --terracotta: #B84A27;
    --brass: #B58225;
    --hairline: rgba(30, 27, 24, 0.16);
}

.vastu-landing-root {
    position: relative;
    width: 100%;
    min-height: 100vh;
    background-color: var(--vellum-bg);
    color: var(--ink);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
    overflow-x: hidden;
}

.vastu-landing-root * {
    box-sizing: border-box;
}

/* Stage 1: Geometric Intro Curtain */
#preloader-curtain {
    position: fixed;
    inset: 0;
    z-index: 9999;
    background-color: #EAE0C8;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    transition: transform 0.85s cubic-bezier(0.76, 0, 0.24, 1), opacity 0.4s ease;
}

#preloader-curtain.lifted {
    transform: translateY(-100%);
    pointer-events: none;
}

.skip-btn {
    position: absolute;
    top: 24px;
    right: 28px;
    padding: 8px 16px;
    border-radius: 999px;
    border: 1px solid rgba(30, 27, 24, 0.25);
    background: #F6F1E3;
    color: #1E1B18;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 700;
    cursor: pointer;
}

.skip-btn:hover {
    border-color: #B84A27;
    color: #B84A27;
}

/* Three.js Canvas strictly behind foreground content */
#hero-webgl {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    z-index: 0;
    pointer-events: none;
    opacity: 0.42;
}

#hero-spotlight {
    position: fixed;
    inset: 0;
    z-index: 1;
    pointer-events: none;
    background: radial-gradient(520px circle at 60% 35%, rgba(181, 130, 37, 0.14), transparent 70%);
}

#cad-crosshair {
    position: fixed;
    width: 28px;
    height: 28px;
    border-radius: 50%;
    border: 1.5px solid rgba(181, 130, 37, 0.72);
    transform: translate(-50%, -50%);
    pointer-events: none;
    z-index: 50;
    display: none;
}
@media (pointer: fine) {
    #cad-crosshair { display: block; }
}

/* Progressive-Enhancement Scroll Reveal */
.reveal-enabled .scroll-reveal {
    opacity: 0;
    transform: translateY(28px);
    will-change: opacity, transform;
}
.reveal-enabled .scroll-reveal.is-visible {
    opacity: 1;
    transform: translateY(0);
    transition: opacity 0.75s cubic-bezier(0.22, 1, 0.36, 1), transform 0.75s cubic-bezier(0.22, 1, 0.36, 1);
}

/* Foreground Container strictly above canvas */
.landing-foreground {
    position: relative;
    z-index: 10;
    width: 100%;
}

/* Sticky Top Navigation */
.landing-sticky-nav {
    position: sticky;
    top: 0;
    z-index: 50;
    background: rgba(234, 224, 200, 0.94);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--hairline);
}

.landing-nav-inner {
    max-width: 1200px;
    margin: 0 auto;
    padding: 14px 28px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
}

.brand-mark {
    display: flex;
    align-items: center;
    gap: 8px;
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.05rem;
    color: var(--ink);
}

.nav-links {
    display: flex;
    align-items: center;
    gap: 18px;
    flex-wrap: wrap;
}

.nav-jump {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--slate);
    text-decoration: none;
    cursor: pointer;
}
.nav-jump:hover { color: var(--terracotta); }

.landing-container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 28px;
}

/* Hero Section */
.hero-section {
    min-height: 78vh;
    display: flex;
    flex-direction: column;
    justify-content: center;
    padding: 52px 0 36px 0;
}

.hero-eyebrow {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    font-weight: 700;
    color: var(--terracotta);
    letter-spacing: 0.1em;
    margin-bottom: 14px;
}

.hero-headline {
    font-family: 'Playfair Display', Georgia, serif;
    font-size: clamp(2.3rem, 4.8vw, 3.9rem);
    font-weight: 800;
    line-height: 1.08;
    color: var(--ink);
    max-width: 820px;
    margin: 0 0 18px 0;
}

.hero-headline .accent {
    color: var(--terracotta);
}

.hero-subtitle {
    font-size: 1.06rem;
    line-height: 1.65;
    color: var(--slate);
    max-width: 680px;
    margin: 0 0 28px 0;
}

.hero-ctas {
    display: flex;
    gap: 14px;
    flex-wrap: wrap;
    margin-bottom: 36px;
}

.btn-primary {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 13px 26px;
    border-radius: 10px;
    border: none;
    background: var(--terracotta);
    color: #FAF7EE !important;
    font-weight: 700;
    font-size: 0.94rem;
    cursor: pointer;
    text-decoration: none;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.btn-primary:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(184, 74, 39, 0.28);
}

.btn-outline {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 13px 22px;
    border-radius: 10px;
    border: 1px solid rgba(30, 27, 24, 0.25);
    background: var(--vellum-card);
    color: var(--ink);
    font-weight: 600;
    font-size: 0.94rem;
    cursor: pointer;
}
.btn-outline:hover {
    border-color: var(--terracotta);
    color: var(--terracotta);
}

/* Telemetry Strip */
.telemetry-strip {
    background: var(--vellum-card);
    border: 1px solid var(--hairline);
    border-radius: 10px;
    padding: 14px 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--ink);
}
.ticker-sep { color: var(--terracotta); }

/* Sections & Cards */
.pipeline-section, .portal-section {
    padding: 52px 0;
}
.portal-section {
    border-top: 1px solid var(--hairline);
    padding-bottom: 84px;
}

.section-kicker {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--brass);
    letter-spacing: 0.1em;
    margin-bottom: 6px;
}

.section-title {
    font-family: 'Syne', sans-serif;
    font-size: 1.85rem;
    font-weight: 800;
    color: var(--ink);
    margin: 0 0 24px 0;
}

.pipeline-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 20px;
}
@media (max-width: 820px) {
    .pipeline-grid { grid-template-columns: 1fr; }
}

.stage-card {
    background: var(--vellum-card);
    border: 1px solid var(--hairline);
    border-radius: 14px;
    padding: 26px;
    box-shadow: 0 8px 24px rgba(30, 27, 24, 0.06);
}
.stage-card:hover {
    border-color: var(--terracotta);
}

.stage-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--terracotta);
    margin-bottom: 10px;
}

.stage-heading {
    font-family: 'Syne', sans-serif;
    font-size: 1.2rem;
    font-weight: 800;
    color: var(--ink);
    margin: 0 0 10px 0;
}

.stage-desc {
    font-size: 0.92rem;
    line-height: 1.6;
    color: var(--slate);
    margin: 0 0 16px 0;
}

.stage-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.stage-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    color: var(--brass);
    background: rgba(181, 130, 37, 0.10);
    border: 1px solid rgba(181, 130, 37, 0.28);
    padding: 3px 9px;
    border-radius: 5px;
}

/* 4-Specialist Carousel */
.specialist-carousel {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin: 18px 0 32px 0;
}
@media (max-width: 900px) {
    .specialist-carousel { grid-template-columns: repeat(2, 1fr); }
}

.spec-card {
    background: var(--vellum-card);
    border: 1px solid var(--hairline);
    border-radius: 12px;
    padding: 18px;
    transition: transform 0.25s ease, border-color 0.25s ease;
    cursor: pointer;
}
.spec-card.active-focus, .spec-card:hover {
    border-color: var(--terracotta);
    transform: translateY(-4px);
}

/* Portal Box & Quick-Launch Cards */
.portal-box {
    background: var(--vellum-card);
    border: 1px solid var(--hairline);
    border-radius: 16px;
    padding: 32px;
    box-shadow: 0 14px 36px rgba(30, 27, 24, 0.08);
}

.portal-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 22px;
}

.preset-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 16px;
    margin-bottom: 24px;
}
@media (max-width: 820px) {
    .preset-grid { grid-template-columns: 1fr; }
}

.preset-card {
    background: var(--vellum-bg);
    border: 1px solid var(--hairline);
    border-radius: 12px;
    padding: 18px;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    gap: 10px;
    transition: transform 0.2s ease, border-color 0.2s ease;
}
.preset-card:hover {
    border-color: var(--terracotta);
    transform: translateY(-3px);
}

.preset-tier {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    color: var(--brass);
    text-transform: uppercase;
}
.preset-name {
    font-family: 'Syne', sans-serif;
    font-size: 1.06rem;
    font-weight: 800;
    color: var(--ink);
}
.preset-specs {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    color: var(--slate);
}
.preset-action {
    font-size: 0.82rem;
    font-weight: 700;
    color: var(--terracotta);
}

#atelier-audio-btn {
    position: fixed;
    right: 22px;
    bottom: 22px;
    z-index: 60;
    background: var(--vellum-card);
    color: var(--ink);
    border: 1px solid rgba(30, 27, 24, 0.25);
    border-radius: 999px;
    padding: 8px 14px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 700;
    cursor: pointer;
}
"""


_LANDING_HTML = """
<div class="vastu-landing-root">
  <!-- STAGE 1: INTRO CURTAIN -->
  <div id="preloader-curtain">
    <button type="button" class="skip-btn" id="skip-intro-btn">Skip Intro ↵</button>
    <div style="text-align:center;">
      <svg viewBox="0 0 200 200" width="168" height="168" style="display:block;margin:0 auto 16px auto;">
        <rect id="svg-rect" x="20" y="20" width="160" height="160" fill="none" stroke="#B84A27" stroke-width="1.8" stroke-dasharray="640" stroke-dashoffset="640" />
        <polygon id="svg-poly" points="100,20 180,100 100,180 20,100" fill="none" stroke="#B58225" stroke-width="1.6" stroke-dasharray="460" stroke-dashoffset="460" />
        <circle id="svg-circle" cx="100" cy="100" r="52" fill="none" stroke="#1E1B18" stroke-width="1.3" stroke-dasharray="340" stroke-dashoffset="340" />
        <circle cx="100" cy="100" r="18" fill="none" stroke="#B84A27" stroke-width="1.4" />
      </svg>
      <div style="font-family:'Syne',sans-serif;font-size:1.35rem;font-weight:800;color:#1E1B18;letter-spacing:0.08em;">
        VASTU ARCHITECT AI
      </div>
      <div id="curtain-pct" style="font-family:'JetBrains Mono',monospace;font-size:0.78rem;color:#4A4339;margin-top:6px;">
        DRAFTING SACRED GEOMETRY • 000%
      </div>
    </div>
  </div>

  <!-- STAGE 3 BACKGROUND CANVAS -->
  <canvas id="hero-webgl"></canvas>
  <div id="hero-spotlight"></div>
  <div id="cad-crosshair"></div>
  <button id="atelier-audio-btn" type="button">🔇 Sound Off</button>

  <!-- FOREGROUND CONTENT (STRICTLY ABOVE CANVAS) -->
  <div class="landing-foreground">
    <nav class="landing-sticky-nav">
      <div class="landing-nav-inner">
        <div class="brand-mark">
          <span>🏛️</span>
          <span>VASTU ARCHITECT <span style="color:#B84A27;">AI</span></span>
        </div>
        <div class="nav-links">
          <a class="nav-jump" data-scroll="top-section">Top</a>
          <a class="nav-jump" data-scroll="system-section">4-Core System</a>
          <a class="nav-jump" data-scroll="specialist-team-section">4-Specialist Team</a>
          <button type="button" class="btn-primary js-launch-studio" data-preset="" style="padding:8px 16px;font-size:0.78rem;">
            Enter Architectural Studio →
          </button>
        </div>
      </div>
    </nav>

    <div class="landing-container">
      <section class="hero-section" id="top-section">
        <div class="hero-eyebrow scroll-reveal" data-delay="0">🧭 VEDIC VASTU SHASTRA • NBC 2016 • REAL-TIME 3D</div>
        <h1 class="hero-headline scroll-reveal" data-delay="90">
          Sacred Geometry Meets <span class="accent">Deterministic</span> Spatial Engineering.
        </h1>
        <p class="hero-subtitle scroll-reveal" data-delay="180">
          Generate zero-overlap residential blueprints, audit Vedic energy quadrants, and step inside every room with a synchronized 3-window 2D CAD, floor-isolated 3D, and furnished interior studio.
        </p>
        <div class="hero-ctas scroll-reveal" data-delay="270">
          <button type="button" class="btn-primary js-launch-studio" id="hero-enter-btn" data-preset="">
            Enter Architectural Studio →
          </button>
          <button type="button" class="btn-outline" id="hero-explore-btn">
            Explore System ↓
          </button>
        </div>

        <div class="telemetry-strip scroll-reveal" data-delay="340">
          <span>08 VEDIC ZONES</span><span class="ticker-sep">•</span>
          <span>NBC 2016 COMPLIANT</span><span class="ticker-sep">•</span>
          <span>3-WINDOW LIVE 3D</span><span class="ticker-sep">•</span>
          <span>₹ INSTANT BOQ</span><span class="ticker-sep">•</span>
          <span>AUTOCAD DXF + GLB</span>
        </div>
      </section>

      <section class="pipeline-section" id="system-section">
        <div class="section-kicker scroll-reveal" data-delay="0">SPATIAL SYNTHESIS PIPELINE</div>
        <h2 class="section-title scroll-reveal" data-delay="90">Four Pillars of Autonomous Residence Design</h2>
        <div class="pipeline-grid">
          <div class="stage-card scroll-reveal" data-delay="0">
            <div class="stage-num">01 / DETERMINISTIC GEOMETRY</div>
            <h3 class="stage-heading">Zero-Overlap Shapely Spatial Packing</h3>
            <p class="stage-desc">
              Automated 2-bay × 4-band grid partitioning strictly inside Indian NBC 2016 setbacks with 3.5–4.5 ft walking corridors and aligned staircase shafts across G, G+1, and G+2 storeys.
            </p>
            <div class="stage-tags">
              <span class="stage-tag">SHAPELY VALIDATED</span>
              <span class="stage-tag">NBC 2016 SETBACKS</span>
              <span class="stage-tag">CORRIDOR SPINE</span>
            </div>
          </div>

          <div class="stage-card scroll-reveal" data-delay="90">
            <div class="stage-num">02 / VEDIC VASTU SHASTRA</div>
            <h3 class="stage-heading">8-Zone Directional Quadrant Intelligence</h3>
            <p class="stage-desc">
              Aligns Master Suite to South-West, Kitchen to Agni South-East, Puja Room to Ishanya North-East, and Sanitary shafts to Vayu North-West with One-Click Vastu Optimization.
            </p>
            <div class="stage-tags">
              <span class="stage-tag">8 VEDIC ZONES</span>
              <span class="stage-tag">BRAHMASTHAN</span>
              <span class="stage-tag">1-CLICK OPTIMIZER</span>
            </div>
          </div>

          <div class="stage-card scroll-reveal" data-delay="180">
            <div class="stage-num">03 / 3-WINDOW LIVE 3D</div>
            <h3 class="stage-heading">Synchronized 2D CAD, 3D Model &amp; Room Diorama</h3>
            <p class="stage-desc">
              Click any room in 2D to isolate it in 3D with full-scale furniture, solar path shadows, smart cutaway walls, and curated interior theme materials.
            </p>
            <div class="stage-tags">
              <span class="stage-tag">60 FPS THREE.JS</span>
              <span class="stage-tag">SOLAR PATH</span>
              <span class="stage-tag">INTERIOR DIORAMA</span>
            </div>
          </div>

          <div class="stage-card scroll-reveal" data-delay="270">
            <div class="stage-num">04 / BUDGET-DRIVEN UNLOCKING</div>
            <h3 class="stage-heading">Smart Land + ₹ Gate &amp; Fabrication Exports</h3>
            <p class="stage-desc">
              Real-time land and budget eligibility locks for Parking, Pool &amp; Home Cinema, plus ₹ Material BOQ, AutoCAD DXF, PDF Dossiers, and pure-Python GLB exports.
            </p>
            <div class="stage-tags">
              <span class="stage-tag">₹ INSTANT BOQ</span>
              <span class="stage-tag">AUTOCAD DXF</span>
              <span class="stage-tag">PDF + GLB</span>
            </div>
          </div>
        </div>
      </section>

      <section class="portal-section" id="specialist-team-section">
        <div class="section-kicker scroll-reveal" data-delay="0">4-SPECIALIST MASTER TEAM</div>
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
          <h2 class="section-title scroll-reveal" data-delay="90" style="margin-bottom:0;">Autonomous Multi-Disciplinary Sign-Off</h2>
          <button type="button" id="cycle-spec-btn" class="btn-outline" style="padding:7px 14px;font-size:0.76rem;">
            Cycle Focus →
          </button>
        </div>

        <div class="specialist-carousel" id="specialist-carousel">
          <div class="spec-card active-focus scroll-reveal" data-delay="0">
            <div style="font-size:1.3rem;">🏛️</div>
            <div style="font-family:'Syne',sans-serif;font-weight:800;margin:6px 0 4px;">Chief Architect</div>
            <div style="font-size:0.82rem;color:#4A4339;line-height:1.45;">Enforces 3.5–4.5 ft walking corridors, natural cross-ventilation &amp; habitable aspect ratios.</div>
          </div>
          <div class="spec-card scroll-reveal" data-delay="90">
            <div style="font-size:1.3rem;">🏗️</div>
            <div style="font-family:'Syne',sans-serif;font-weight:800;margin:6px 0 4px;">Structural Engineer</div>
            <div style="font-size:0.82rem;color:#4A4339;line-height:1.45;">Validates ≥7.5'×11' stacked staircase cores, wet-shaft alignment &amp; ≤16 ft RCC spans.</div>
          </div>
          <div class="spec-card scroll-reveal" data-delay="180">
            <div style="font-size:1.3rem;">🧱</div>
            <div style="font-family:'Syne',sans-serif;font-weight:800;margin:6px 0 4px;">Master Builder</div>
            <div style="font-size:0.82rem;color:#4A4339;line-height:1.45;">Verifies 9″ outer / 4.5″ inner brick walls, door swing clearances &amp; ₹ Lakh BOQ fit.</div>
          </div>
          <div class="spec-card scroll-reveal" data-delay="270">
            <div style="font-size:1.3rem;">🛋️</div>
            <div style="font-family:'Syne',sans-serif;font-weight:800;margin:6px 0 4px;">Interior Designer</div>
            <div style="font-size:0.82rem;color:#4A4339;line-height:1.45;">Audits full-scale furniture clearances: ≥9.5' bedrooms, ≥12' living &amp; ≥5'×7' baths.</div>
          </div>
        </div>

        <div class="portal-box">
          <div class="portal-header">
            <div>
              <div class="section-kicker scroll-reveal" data-delay="0">READY TO DESIGN</div>
              <h3 class="section-title scroll-reveal" data-delay="90" style="margin-bottom:0;">Enter the Architectural Studio</h3>
            </div>
            <button type="button" class="btn-primary js-launch-studio" id="portal-launch-btn" data-preset="">
              Launch Main Working Area →
            </button>
          </div>

          <div class="preset-grid">
            <div class="preset-card js-launch-studio scroll-reveal" data-delay="0" data-preset="starter">
              <div>
                <div class="preset-tier">Starter Residence</div>
                <div class="preset-name">Starter 2BHK • ₹25L</div>
              </div>
              <div class="preset-specs">25×45 ft • East • 1 Floor • Modern Minimalist</div>
              <div class="preset-action">Load Starter 2BHK →</div>
            </div>

            <div class="preset-card js-launch-studio scroll-reveal" data-delay="90" data-preset="duplex">
              <div>
                <div class="preset-tier">Vedic Family Home</div>
                <div class="preset-name">Vastu 3BHK Duplex • ₹55L</div>
              </div>
              <div class="preset-specs">30×50 ft • North • 2 Floors • Neo-Vedic Teak</div>
              <div class="preset-action">Load 3BHK Duplex →</div>
            </div>

            <div class="preset-card js-launch-studio scroll-reveal" data-delay="180" data-preset="luxury">
              <div>
                <div class="preset-tier">Flagship Estate (G+2)</div>
                <div class="preset-name">Luxury 4BHK Villa • ₹1.1Cr</div>
              </div>
              <div class="preset-specs">40×60 ft • North • 3 Floors • Pool &amp; Cinema</div>
              <div class="preset-action">Load Luxury Villa →</div>
            </div>
          </div>
        </div>
      </section>
    </div>
  </div>
</div>
"""


_LANDING_JS = """
export default function(component) {
    const { setTriggerValue, parentElement } = component;
    const root = parentElement || document;

    // 1. Progressive-Enhancement Scroll Reveal + Intro Curtain
    const rootContainer = root.querySelector('.vastu-landing-root');
    if (rootContainer) {
        rootContainer.classList.add('reveal-enabled');
    }

    const revealElements = Array.from(root.querySelectorAll('.scroll-reveal'));
    const showElement = (el) => {
        if (!el || el.classList.contains('is-visible')) return;
        const delayMs = parseInt(el.getAttribute('data-delay') || '0', 10);
        if (delayMs > 0) {
            el.style.transitionDelay = `${delayMs}ms`;
        }
        el.classList.add('is-visible');
    };

    const checkScrollReveals = () => {
        const vh = window.innerHeight || 900;
        revealElements.forEach((el) => {
            if (el.classList.contains('is-visible')) return;
            const rect = el.getBoundingClientRect();
            if (rect.top < vh * 0.94) {
                showElement(el);
            }
        });
    };

    if ('IntersectionObserver' in window) {
        const io = new IntersectionObserver(
            (entries) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        showElement(entry.target);
                        io.unobserve(entry.target);
                    }
                });
            },
            { threshold: 0.08, rootMargin: '0px 0px -40px 0px' }
        );
        revealElements.forEach((el) => io.observe(el));
    }

    window.addEventListener('scroll', checkScrollReveals, { passive: true });
    const stMainScroll = document.querySelector('[data-testid="stMain"]');
    if (stMainScroll) {
        stMainScroll.addEventListener('scroll', checkScrollReveals, { passive: true });
    }

    // Intro Curtain (auto-lift at ~2.0s + Skip Intro)
    const curtain = root.querySelector('#preloader-curtain');
    const pctEl = root.querySelector('#curtain-pct');
    const rectEl = root.querySelector('#svg-rect');
    const polyEl = root.querySelector('#svg-poly');
    const circEl = root.querySelector('#svg-circle');
    const skipBtn = root.querySelector('#skip-intro-btn');

    let curtainDone = false;
    const liftCurtain = () => {
        if (curtainDone || !curtain) return;
        curtainDone = true;
        curtain.classList.add('lifted');
        // Stagger above-the-fold hero reveals immediately after curtain lifts
        const heroReveals = Array.from(root.querySelectorAll('.hero-section .scroll-reveal'));
        heroReveals.forEach((el, idx) => {
            setTimeout(() => showElement(el), idx * 75);
        });
        checkScrollReveals();
        setTimeout(() => {
            curtain.style.display = 'none';
        }, 850);
    };

    if (skipBtn) {
        skipBtn.onclick = liftCurtain;
    }

    const startTime = performance.now();
    const duration = 1900;
    const stepCurtain = (now) => {
        if (curtainDone) return;
        const p = Math.min(1, (now - startTime) / duration);
        const eased = 1 - Math.pow(1 - p, 3);
        const pct = Math.round(eased * 100);
        if (pctEl) pctEl.textContent = `DRAFTING SACRED GEOMETRY • ${String(pct).padStart(3, '0')}%`;
        if (rectEl) rectEl.setAttribute('stroke-dashoffset', String(640 - 640 * eased));
        if (polyEl) polyEl.setAttribute('stroke-dashoffset', String(460 - 460 * eased));
        if (circEl) circEl.setAttribute('stroke-dashoffset', String(340 - 340 * eased));
        if (p < 1) {
            requestAnimationFrame(stepCurtain);
        } else {
            setTimeout(liftCurtain, 140);
        }
    };
    requestAnimationFrame(stepCurtain);

    // 2. Wire EVERY Studio launch button/card to Streamlit v2 trigger (no window.top.location)
    root.querySelectorAll('.js-launch-studio').forEach((el) => {
        el.onclick = (e) => {
            e.preventDefault();
            const preset = el.getAttribute('data-preset') || '';
            setTriggerValue('launch', { view: 'studio', preset });
        };
    });

    // 3. Smooth scroll for nav links & Explore System CTA
    const scrollToId = (id) => {
        const target = root.querySelector(`#${id}`);
        if (target) {
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    };
    root.querySelectorAll('.nav-jump').forEach((link) => {
        link.onclick = (e) => {
            e.preventDefault();
            scrollToId(link.getAttribute('data-scroll'));
        };
    });
    const exploreBtn = root.querySelector('#hero-explore-btn');
    if (exploreBtn) {
        exploreBtn.onclick = () => scrollToId('system-section');
    }

    // 4. 4-Specialist Focus Cycle
    let specIdx = 0;
    const specCards = Array.from(root.querySelectorAll('#specialist-carousel .spec-card'));
    const cycleBtn = root.querySelector('#cycle-spec-btn');
    if (cycleBtn && specCards.length) {
        cycleBtn.onclick = () => {
            specCards[specIdx].classList.remove('active-focus');
            specIdx = (specIdx + 1) % specCards.length;
            specCards[specIdx].classList.add('active-focus');
        };
    }

    // 5. CAD Crosshair + Radial Spotlight
    const crosshair = root.querySelector('#cad-crosshair');
    const spotlight = root.querySelector('#hero-spotlight');
    window.addEventListener('mousemove', (e) => {
        if (crosshair) {
            crosshair.style.left = e.clientX + 'px';
            crosshair.style.top = e.clientY + 'px';
        }
        if (spotlight) {
            spotlight.style.background = `radial-gradient(520px circle at ${e.clientX}px ${e.clientY}px, rgba(181, 130, 37, 0.14), transparent 70%)`;
        }
    }, { passive: true });

    // 6. Web Audio API Atelier Sound Toggle
    let audioCtx = null;
    let audioGain = null;
    let soundOn = false;
    const audioBtn = root.querySelector('#atelier-audio-btn');
    if (audioBtn) {
        audioBtn.onclick = () => {
            const Ctx = window.AudioContext || window.webkitAudioContext;
            if (!Ctx) return;
            if (!soundOn) {
                if (!audioCtx) {
                    audioCtx = new Ctx();
                    audioGain = audioCtx.createGain();
                    audioGain.gain.value = 0.03;
                    audioGain.connect(audioCtx.destination);
                    [196.0, 293.66, 392.0].forEach((freq) => {
                        const osc = audioCtx.createOscillator();
                        osc.type = 'sine';
                        osc.frequency.value = freq;
                        osc.connect(audioGain);
                        osc.start();
                    });
                } else if (audioCtx.state === 'suspended') {
                    audioCtx.resume();
                }
                audioGain.gain.value = 0.03;
                soundOn = true;
                audioBtn.textContent = '🔊 Atelier Sound';
            } else {
                if (audioGain) audioGain.gain.value = 0.0;
                soundOn = false;
                audioBtn.textContent = '🔇 Sound Off';
            }
        };
    }

    // 7. Three.js 3D Pavilion (loaded via ES module import, strictly z-index: 0)
    const canvas = root.querySelector('#hero-webgl');
    if (canvas) {
        import('https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js')
            .then((THREE) => {
                const scene = new THREE.Scene();
                const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 200);
                camera.position.set(16, 12, 18);
                camera.lookAt(0, 1.8, 0);

                const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
                renderer.setSize(window.innerWidth, window.innerHeight);
                renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

                scene.add(new THREE.AmbientLight(0xfff7e6, 0.9));
                const sun = new THREE.DirectionalLight(0xffdfb0, 1.25);
                sun.position.set(12, 22, 14);
                scene.add(sun);

                const houseGroup = new THREE.Group();
                scene.add(houseGroup);

                const floor1 = new THREE.Group();
                const floor2 = new THREE.Group();
                const roof = new THREE.Group();
                houseGroup.add(floor1, floor2, roof);

                const slabMat = new THREE.MeshStandardMaterial({ color: 0xded3b8, roughness: 0.85 });
                const wallMat = new THREE.MeshStandardMaterial({ color: 0xf6f1e3, roughness: 0.72 });
                const accentMat = new THREE.MeshStandardMaterial({ color: 0xb84a27, roughness: 0.55 });

                const plinth = new THREE.Mesh(new THREE.BoxGeometry(9.2, 0.4, 12.2), slabMat);
                plinth.position.y = 0.2;
                floor1.add(plinth);

                const f1Box = new THREE.Mesh(new THREE.BoxGeometry(8.2, 2.8, 10.6), wallMat);
                f1Box.position.y = 1.8;
                floor1.add(f1Box);

                const f2Slab = new THREE.Mesh(new THREE.BoxGeometry(8.8, 0.3, 11.2), slabMat);
                f2Slab.position.y = 3.35;
                floor2.add(f2Slab);

                const f2Box = new THREE.Mesh(new THREE.BoxGeometry(7.6, 2.7, 9.6), wallMat);
                f2Box.position.y = 4.85;
                floor2.add(f2Box);

                const roofSlab = new THREE.Mesh(new THREE.BoxGeometry(8.4, 0.28, 10.2), slabMat);
                roofSlab.position.y = 6.34;
                roof.add(roofSlab);

                const pergola = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.16, 4.2), accentMat);
                pergola.position.set(-1.5, 6.65, 1.8);
                roof.add(pergola);

                const grid = new THREE.GridHelper(28, 28, 0xb58225, 0xcbbfa6);
                grid.position.y = 0.01;
                scene.add(grid);

                const getScrollNorm = () => {
                    const stMain = document.querySelector('[data-testid="stMain"]');
                    const y = (stMain && stMain.scrollTop) ? stMain.scrollTop : window.scrollY;
                    const maxS = Math.max(1, (stMain ? stMain.scrollHeight : document.documentElement.scrollHeight) - window.innerHeight);
                    return Math.min(1, Math.max(0, y / maxS));
                };

                window.addEventListener('resize', () => {
                    camera.aspect = window.innerWidth / window.innerHeight;
                    camera.updateProjectionMatrix();
                    renderer.setSize(window.innerWidth, window.innerHeight);
                });

                const animate = () => {
                    requestAnimationFrame(animate);
                    const s = getScrollNorm();
                    const explode = s > 0.25 && s < 0.78 ? Math.sin(((s - 0.25) / 0.53) * Math.PI) * 2.4 : 0;
                    floor2.position.y += (explode - floor2.position.y) * 0.08;
                    roof.position.y += (explode * 1.9 - roof.position.y) * 0.08;
                    const targetRotY = -0.5 + s * Math.PI * 0.85;
                    houseGroup.rotation.y += (targetRotY - houseGroup.rotation.y) * 0.06;
                    renderer.render(scene, camera);
                };
                animate();
            })
            .catch(() => {
                // Graceful fallback if offline
            });
    }
}
"""


# Register Components v2 ONCE at module level
_LANDING_COMPONENT = st.components.v2.component(
    "vastu_landing_showcase",
    html=_LANDING_HTML,
    css=_LANDING_CSS,
    js=_LANDING_JS,
    isolate_styles=False,
)


def render_landing_showcase(height: int = 2250) -> Optional[Dict[str, Any]]:
    """
    Mount the native Components v2 Landing Showcase directly in the DOM.
    Returns the trigger payload dict {'view': 'studio', 'preset': ...} when a CTA is clicked, else None.
    """
    res = _LANDING_COMPONENT(
        key="vastu_landing_v2",
        width="stretch",
        height="content",
        on_launch_change=lambda: None,
    )
    if res is None:
        return None
    launch_val = getattr(res, "launch", None)
    if launch_val is None and isinstance(res, dict):
        launch_val = res.get("launch")
    return launch_val
