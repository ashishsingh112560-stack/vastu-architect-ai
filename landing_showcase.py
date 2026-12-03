"""
landing_showcase.py
Editorial Architectural Opening Intro & Scroll-Choreographed Showcase for Vastu Architect AI.
Warm Architectural Vellum palette:
  #EAE0C8 (Vellum), #1E1B18 (Charcoal-Sepia Ink), #665E52 (Umber Slate), #B84A27 (Terracotta CTA), #B58225 (Brass Accent)
"""

from __future__ import annotations
import streamlit.components.v1 as components


def render_landing_showcase(height: int = 2250):
    """
    Renders the 3-Phase editorial architectural landing showcase inside Streamlit:
    - Phase 1: 100vh Precision Curtain Preloader (SVG Mandala draw + 000-100% counter + masked Syne lines + Skip Intro)
    - Phase 2: Scroll-choreographed WebGL Pavilion Hero, Live Telemetry Ticker, and 4-Stage Pipeline
    - Phase 3: Quick-Launch Residence Cards + 'Launch Main Working Area ->' portal handoff
    """
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vastu Architect AI — Sacred Geometry & Spatial Engineering</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Syne:wght@700;800&display=swap" rel="stylesheet">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>

    <style>
        :root {
            --obsidian: #EAE0C8;
            --vellum: #1E1B18;
            --vellum-card: #F6F1E3;
            --slate: #4A4339;
            --terracotta: #B84A27;
            --brass: #B58225;
            --hairline: rgba(30, 27, 24, 0.16);
            --ease-expo: cubic-bezier(0.76, 0, 0.24, 1);
            --ease-spring: cubic-bezier(0.22, 1, 0.36, 1);
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        html, body {
            width: 100%;
            min-height: 100vh;
            margin: 0;
            background: #EAE0C8;
            background-color: var(--obsidian);
            color: var(--vellum);
            font-family: 'Plus Jakarta Sans', sans-serif;
            overflow-x: hidden;
            overflow-y: visible;
            scroll-behavior: smooth;
        }

        /* PRECISION BRASS CAD CROSSHAIR & SPOTLIGHT */
        #cad-crosshair {
            position: fixed;
            width: 30px;
            height: 30px;
            border: 1.5px solid rgba(181, 130, 37, 0.72);
            border-radius: 50%;
            pointer-events: none;
            z-index: 9990;
            transform: translate(-50%, -50%);
            transition: transform 0.08s ease-out;
            display: none;
        }
        #cad-crosshair::before, #cad-crosshair::after {
            content: '';
            position: absolute;
            background: rgba(184, 74, 39, 0.55);
        }
        #cad-crosshair::before { left: 50%; top: -5px; width: 1px; height: 40px; }
        #cad-crosshair::after  { top: 50%; left: -5px; height: 1px; width: 40px; }
        @media (pointer: fine) {
            #cad-crosshair { display: block; }
        }
        #hero-spotlight {
            position: fixed;
            inset: 0;
            z-index: 1;
            pointer-events: none;
            background: radial-gradient(520px circle at 50% 40%, rgba(181, 130, 37, 0.14), transparent 70%);
        }
        .specialist-carousel {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 14px;
            margin: 22px 0 30px 0;
            perspective: 1000px;
        }
        @media (max-width: 900px) {
            .specialist-carousel { grid-template-columns: repeat(2, 1fr); }
        }
        .spec-card {
            background: #F6F1E3;
            border: 1px solid rgba(30, 27, 24, 0.18);
            border-radius: 12px;
            padding: 18px;
            opacity: 1;
            transition: transform 0.35s var(--ease-spring), border-color 0.25s ease, box-shadow 0.25s ease;
            transform: rotateY(0deg);
        }
        .spec-card.active-focus, .spec-card:hover {
            border-color: #B84A27;
            transform: translateY(-4px) scale(1.02);
            box-shadow: 0 12px 28px rgba(30, 27, 24, 0.12);
        }
        #atelier-audio-btn {
            position: fixed;
            right: 22px;
            bottom: 22px;
            z-index: 60;
            background: #F6F1E3;
            color: #1E1B18;
            border: 1px solid rgba(30, 27, 24, 0.25);
            border-radius: 999px;
            padding: 8px 14px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            font-weight: 700;
            cursor: pointer;
            box-shadow: 0 6px 18px rgba(30, 27, 24, 0.12);
        }
        #atelier-audio-btn:hover { border-color: #B84A27; color: #B84A27; }

        /* =========================================================
           PHASE 1: ARCHITECTURAL CURTAIN PRELOADER (100vh)
           ========================================================= */
        #preloader-curtain {
            position: fixed;
            inset: 0;
            z-index: 9999;
            background-color: var(--obsidian);
            background-image:
                radial-gradient(rgba(244, 242, 237, 0.055) 1px, transparent 1px),
                linear-gradient(to right, rgba(244, 242, 237, 0.02) 1px, transparent 1px),
                linear-gradient(to bottom, rgba(244, 242, 237, 0.02) 1px, transparent 1px);
            background-size: 28px 28px, 140px 140px, 140px 140px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            padding: 32px 44px;
            transition: transform 0.9s var(--ease-expo);
            will-change: transform;
        }

        #preloader-curtain.lifted {
            transform: translateY(-105%);
            pointer-events: none;
        }

        .curtain-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .coord-readout {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            letter-spacing: 0.12em;
            color: var(--slate);
            font-variant-numeric: tabular-nums;
        }

        .skip-btn {
            background: rgba(244, 242, 237, 0.04);
            border: 1px solid rgba(244, 242, 237, 0.16);
            color: var(--vellum);
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            font-weight: 600;
            padding: 7px 14px;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.2s var(--ease-spring);
        }

        .skip-btn:hover {
            border-color: var(--brass);
            color: var(--brass);
            background: rgba(229, 169, 60, 0.10);
        }

        .curtain-center {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 24px;
            text-align: center;
        }

        .mandala-svg {
            width: 190px;
            height: 190px;
            overflow: visible;
        }

        .draw-line {
            fill: none;
            stroke-linecap: round;
            stroke-linejoin: round;
            stroke-dasharray: 600;
            stroke-dashoffset: 600;
            animation: svgDraw 1.9s var(--ease-expo) forwards;
        }

        .draw-line.delay-1 { animation-delay: 0.15s; }
        .draw-line.delay-2 { animation-delay: 0.35s; }
        .draw-line.delay-3 { animation-delay: 0.55s; }

        @keyframes svgDraw {
            to { stroke-dashoffset: 0; }
        }

        .line-mask {
            overflow: hidden;
            display: block;
        }

        .mask-inner {
            display: inline-block;
            transform: translateY(115%);
            animation: maskSlideUp 0.85s var(--ease-spring) forwards;
        }

        .mask-inner.d1 { animation-delay: 0.2s; }
        .mask-inner.d2 { animation-delay: 0.38s; }

        @keyframes maskSlideUp {
            to { transform: translateY(0%); }
        }

        .curtain-title {
            font-family: 'Syne', sans-serif;
            font-size: clamp(1.75rem, 4vw, 3.1rem);
            font-weight: 800;
            letter-spacing: -0.03em;
            color: var(--vellum);
            line-height: 1.08;
        }

        .curtain-subtitle {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.82rem;
            letter-spacing: 0.18em;
            color: var(--brass);
            margin-top: 6px;
        }

        .curtain-bottom {
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            border-top: 1px solid var(--hairline);
            padding-top: 16px;
        }

        .progress-bar-track {
            width: 240px;
            height: 2px;
            background: rgba(244, 242, 237, 0.10);
            border-radius: 2px;
            overflow: hidden;
            margin-top: 8px;
        }

        .progress-bar-fill {
            height: 100%;
            width: 0%;
            background: linear-gradient(90deg, var(--terracotta), var(--brass));
            transition: width 0.08s linear;
        }

        .pct-counter {
            font-family: 'JetBrains Mono', monospace;
            font-size: 2.2rem;
            font-weight: 700;
            color: var(--vellum);
            font-variant-numeric: tabular-nums;
            line-height: 1;
        }

        /* =========================================================
           PHASE 2: FIXED INTERACTIVE 3D WEBGL PAVILION CANVAS
           ========================================================= */
        #hero-webgl {
            position: fixed;
            inset: 0;
            width: 100%;
            height: 100%;
            z-index: 0;
            pointer-events: none;
        }

        .canvas-vignette {
            position: fixed;
            inset: 0;
            z-index: 1;
            background:
                radial-gradient(circle at 72% 45%, rgba(234, 224, 200, 0.18) 0%, rgba(234, 224, 200, 0.65) 65%, rgba(234, 224, 200, 0.88) 100%);
            pointer-events: none;
        }

        /* =========================================================
           FOREGROUND SCROLL CHOREOGRAPHY
           ========================================================= */
        main {
            position: relative;
            z-index: 2;
            width: 100%;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 36px;
        }

        /* TOP STICKY NAV BAR */
        .hero-nav {
            position: sticky;
            top: 0;
            z-index: 50;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            padding: 16px 24px;
            margin: 0 -24px;
            background: rgba(234, 224, 200, 0.94);
            backdrop-filter: blur(12px);
            border-bottom: 1px solid var(--hairline);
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
            color: #4A4339;
            text-decoration: none;
            cursor: pointer;
            letter-spacing: 0.04em;
        }
        .nav-jump:hover { color: #B84A27; }

        .brand-mark {
            display: flex;
            align-items: center;
            gap: 10px;
            font-family: 'Syne', sans-serif;
            font-weight: 800;
            font-size: 1.15rem;
            letter-spacing: -0.02em;
        }

        .nav-meta {
            display: flex;
            align-items: center;
            gap: 14px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            color: var(--slate);
        }

        .live-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: var(--brass);
            box-shadow: 0 0 10px var(--brass);
        }

        /* HERO STAGE (100vh) */
        .hero-section {
            min-height: 92vh;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            padding-bottom: 56px;
        }

        .hero-content {
            max-width: 720px;
            padding: 56px 0 32px 0;
        }

        .hero-eyebrow {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.14em;
            color: var(--brass);
            background: rgba(229, 169, 60, 0.10);
            border: 1px solid rgba(229, 169, 60, 0.30);
            padding: 5px 12px;
            border-radius: 999px;
            margin-bottom: 22px;
        }

        .hero-headline {
            font-family: 'Syne', sans-serif;
            font-size: clamp(2.4rem, 5.2vw, 4.3rem);
            font-weight: 800;
            letter-spacing: -0.035em;
            line-height: 1.02;
            color: var(--vellum);
            margin-bottom: 22px;
        }

        .hero-headline .accent {
            color: var(--terracotta);
        }

        .hero-subtitle {
            font-size: 1.06rem;
            line-height: 1.6;
            color: var(--slate);
            max-width: 590px;
            margin-bottom: 34px;
        }

        .hero-ctas {
            display: flex;
            flex-wrap: wrap;
            gap: 14px;
            align-items: center;
        }

        .btn-primary {
            background: var(--terracotta);
            color: var(--obsidian);
            border: 1px solid var(--brass);
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.96rem;
            font-weight: 800;
            padding: 14px 26px;
            border-radius: 9px;
            cursor: pointer;
            box-shadow: 0 8px 28px rgba(217, 107, 39, 0.42);
            transition: all 0.25s var(--ease-spring);
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }

        .btn-primary:hover {
            background: var(--brass);
            color: var(--obsidian);
            transform: translateY(-2px);
            box-shadow: 0 12px 34px rgba(229, 169, 60, 0.50);
        }

        .btn-outline {
            background: rgba(244, 242, 237, 0.04);
            color: var(--vellum);
            border: 1px solid rgba(244, 242, 237, 0.20);
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.94rem;
            font-weight: 600;
            padding: 14px 24px;
            border-radius: 9px;
            cursor: pointer;
            transition: all 0.25s var(--ease-spring);
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }

        .btn-outline:hover {
            border-color: var(--terracotta);
            color: var(--brass);
            background: rgba(217, 107, 39, 0.10);
            transform: translateY(-2px);
        }

        /* LIVE TELEMETRY TICKER STRIP */
        .telemetry-strip {
            border-top: 1px solid var(--hairline);
            border-bottom: 1px solid var(--hairline);
            background: #F6F1E3;
            padding: 14px 18px;
            border-radius: 8px;
            overflow: hidden;
        }

        .ticker-track {
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 16px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.76rem;
            font-weight: 600;
            letter-spacing: 0.10em;
            color: var(--vellum);
            font-variant-numeric: tabular-nums;
        }

        .ticker-item {
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }

        .ticker-sep {
            color: var(--terracotta);
            font-weight: 800;
        }

        /* 4-STAGE SCROLL-REVEAL PIPELINE */
        .pipeline-section {
            padding: 84px 0 64px 0;
        }

        .section-head {
            margin-bottom: 42px;
        }

        .section-kicker {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            letter-spacing: 0.14em;
            color: var(--brass);
            text-transform: uppercase;
            margin-bottom: 8px;
        }

        .section-title {
            font-family: 'Syne', sans-serif;
            font-size: clamp(1.7rem, 3vw, 2.45rem);
            font-weight: 800;
            letter-spacing: -0.025em;
            color: var(--vellum);
        }

        .pipeline-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 22px;
        }

        @media (max-width: 820px) {
            .pipeline-grid { grid-template-columns: 1fr; }
        }

        .stage-card {
            background: #F6F1E3;
            border: 1px solid rgba(30, 27, 24, 0.16);
            border-radius: 14px;
            padding: 28px 28px 26px 28px;
            box-shadow: 0 8px 24px rgba(30, 27, 24, 0.06);
            opacity: 0;
            transform: translateY(36px);
            clip-path: inset(0 0 14% 0);
            transition:
                opacity 0.75s var(--ease-spring),
                transform 0.75s var(--ease-spring),
                clip-path 0.8s var(--ease-spring),
                border-color 0.25s ease,
                box-shadow 0.25s ease;
            transform-style: preserve-3d;
        }

        .stage-card.in-view {
            opacity: 1;
            transform: translateY(0);
            clip-path: inset(0 0 0% 0);
        }

        .stage-card:nth-child(2) { transition-delay: 0.10s; }
        .stage-card:nth-child(3) { transition-delay: 0.18s; }
        .stage-card:nth-child(4) { transition-delay: 0.26s; }

        .stage-card:hover {
            border-color: #B84A27;
            box-shadow: 0 14px 32px rgba(30, 27, 24, 0.12);
        }

        .stage-num {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.76rem;
            font-weight: 700;
            color: var(--terracotta);
            letter-spacing: 0.10em;
            margin-bottom: 12px;
        }

        .stage-heading {
            font-family: 'Syne', sans-serif;
            font-size: 1.28rem;
            font-weight: 800;
            color: var(--vellum);
            margin-bottom: 10px;
            letter-spacing: -0.02em;
        }

        .stage-desc {
            font-size: 0.92rem;
            line-height: 1.6;
            color: var(--slate);
            margin-bottom: 18px;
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
            background: rgba(229, 169, 60, 0.10);
            border: 1px solid rgba(229, 169, 60, 0.25);
            padding: 3px 9px;
            border-radius: 5px;
        }

        /* =========================================================
           PHASE 3: ENTER THE ARCHITECTURAL STUDIO PORTAL SECTION
           ========================================================= */
        .portal-section {
            padding: 56px 0 84px 0;
            border-top: 1px solid var(--hairline);
        }

        .portal-box {
            background: #F6F1E3;
            border: 1px solid rgba(30, 27, 24, 0.16);
            border-radius: 16px;
            padding: 38px 34px;
            box-shadow: 0 14px 36px rgba(30, 27, 24, 0.08);
        }

        .portal-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            flex-wrap: wrap;
            gap: 18px;
            margin-bottom: 28px;
        }

        .preset-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 16px;
            margin-bottom: 28px;
        }

        @media (max-width: 820px) {
            .preset-grid { grid-template-columns: 1fr; }
        }

        .preset-card {
            background: #EAE0C8;
            border: 1px solid rgba(30, 27, 24, 0.16);
            border-radius: 12px;
            padding: 20px;
            cursor: pointer;
            text-align: left;
            transition: all 0.25s var(--ease-spring);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            gap: 12px;
        }

        .preset-card:hover {
            border-color: #B84A27;
            transform: translateY(-4px);
            background: #F6F1E3;
            box-shadow: 0 12px 28px rgba(30, 27, 24, 0.12);
        }

        .preset-tier {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            color: var(--brass);
            text-transform: uppercase;
            letter-spacing: 0.1em;
        }

        .preset-name {
            font-family: 'Syne', sans-serif;
            font-size: 1.08rem;
            font-weight: 800;
            color: var(--vellum);
        }

        .preset-specs {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            color: var(--slate);
            font-variant-numeric: tabular-nums;
        }

        .preset-action {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            font-weight: 700;
            color: var(--terracotta);
        }

        .portal-launch-row {
            display: flex;
            justify-content: center;
            padding-top: 8px;
        }

        .btn-launch-xl {
            background: var(--terracotta);
            color: var(--obsidian);
            border: 1px solid var(--brass);
            font-family: 'Syne', sans-serif;
            font-size: 1.08rem;
            font-weight: 800;
            padding: 16px 38px;
            border-radius: 10px;
            cursor: pointer;
            box-shadow: 0 10px 34px rgba(217, 107, 39, 0.45);
            transition: all 0.25s var(--ease-spring);
        }

        .btn-launch-xl:hover {
            background: var(--brass);
            color: var(--obsidian);
            transform: translateY(-2px) scale(1.01);
            box-shadow: 0 14px 40px rgba(229, 169, 60, 0.55);
        }
    </style>
</head>
<body>
    <!-- PHASE 1: EDITORIAL ARCHITECTURAL OPENING CURTAIN (100vh) -->
    <div id="preloader-curtain">
        <div class="curtain-top">
            <div class="coord-readout">28.6139° N · 77.2090° E // VEDIC MANDALA ENGINE</div>
            <button class="skip-btn" id="skip-intro-btn">Skip Intro ↵</button>
        </div>

        <div class="curtain-center">
            <!-- Self-drawing SVG Vastu Purusha Mandala & Golden Ratio Construction Lines -->
            <svg class="mandala-svg" viewBox="0 0 200 200">
                <!-- Outer Vastu Purusha Square -->
                <rect class="draw-line" x="20" y="20" width="160" height="160" stroke="#F4F2ED" stroke-width="1.4" />
                <!-- 3x3 Navagraha / Brahmasthan Subdivision -->
                <line class="draw-line delay-1" x1="73.3" y1="20" x2="73.3" y2="180" stroke="rgba(244,242,237,0.45)" stroke-width="0.9" />
                <line class="draw-line delay-1" x1="126.7" y1="20" x2="126.7" y2="180" stroke="rgba(244,242,237,0.45)" stroke-width="0.9" />
                <line class="draw-line delay-1" x1="20" y1="73.3" x2="180" y2="73.3" stroke="rgba(244,242,237,0.45)" stroke-width="0.9" />
                <line class="draw-line delay-1" x1="20" y1="126.7" x2="180" y2="126.7" stroke="rgba(244,242,237,0.45)" stroke-width="0.9" />
                <!-- Golden Ratio Construction Diagonals & Sacred Rotated Diamond -->
                <polygon class="draw-line delay-2" points="100,20 180,100 100,180 20,100" stroke="#E5A93C" stroke-width="1.6" />
                <circle class="draw-line delay-2" cx="100" cy="100" r="56.5" stroke="#D96B27" stroke-width="1.2" />
                <circle class="draw-line delay-3" cx="100" cy="100" r="22" stroke="#E5A93C" stroke-width="1.4" />
                <line class="draw-line delay-3" x1="20" y1="20" x2="180" y2="180" stroke="rgba(229,169,60,0.45)" stroke-width="0.8" />
                <line class="draw-line delay-3" x1="180" y1="20" x2="20" y2="180" stroke="rgba(229,169,60,0.45)" stroke-width="0.8" />
            </svg>

            <div>
                <div class="line-mask">
                    <span class="mask-inner d1 curtain-title">VASTU ARCHITECT AI</span>
                </div>
                <div class="line-mask">
                    <span class="mask-inner d2 curtain-subtitle">SACRED GEOMETRY & SPATIAL ENGINEERING</span>
                </div>
            </div>
        </div>

        <div class="curtain-bottom">
            <div>
                <div class="coord-readout">INITIALIZING 3-WINDOW WEBGL STUDIO</div>
                <div class="progress-bar-track">
                    <div class="progress-bar-fill" id="curtain-bar"></div>
                </div>
            </div>
            <div class="pct-counter" id="curtain-pct">000%</div>
        </div>
    </div>

    <!-- FIXED 3D WEBGL PAVILION BACKGROUND -->
    <canvas id="hero-webgl"></canvas>
    <div class="canvas-vignette"></div>
    <div id="hero-spotlight"></div>
    <div id="cad-crosshair"></div>
    <button id="atelier-audio-btn" type="button" title="Toggle Ambient Atelier Sound">🔇 Sound Off</button>

    <!-- PHASE 2 & 3: SCROLL-CHOREOGRAPHED MAIN SHOWCASE -->
    <main>
        <div class="container">
            <section class="hero-section" id="top-section">
                <nav class="hero-nav">
                    <div class="brand-mark">
                        <span>🏛️</span>
                        <span>VASTU ARCHITECT <span style="color: var(--terracotta);">AI</span></span>
                    </div>
                    <div class="nav-links">
                        <a class="nav-jump" href="#top-section" onclick="scrollToSection('top-section'); return false;">Top</a>
                        <a class="nav-jump" href="#system-section" onclick="scrollToSection('system-section'); return false;">4-Core System</a>
                        <a class="nav-jump" href="#specialist-team-section" onclick="scrollToSection('specialist-team-section'); return false;">4-Specialist Team</a>
                        <a href="?view=studio" target="_top" class="btn-primary" style="padding:8px 16px;font-size:0.78rem;text-decoration:none;" onclick="window.top.location.search='?view=studio'; return false;">Enter Architectural Studio →</a>
                    </div>
                </nav>

                <div class="hero-content">
                    <div class="hero-eyebrow">
                        <span>🧭</span> VEDIC VASTU SHASTRA • NBC 2016 • REAL-TIME 3D
                    </div>
                    <h1 class="hero-headline">
                        Sacred Geometry Meets <span class="accent">Deterministic</span> Spatial Engineering.
                    </h1>
                    <p class="hero-subtitle">
                        Generate zero-overlap residential blueprints, audit Vedic energy quadrants, and step inside every room with a synchronized 3-window 2D CAD, floor-isolated 3D, and furnished interior studio.
                    </p>
                    <div class="hero-ctas">
                        <a href="?view=studio" target="_top" class="btn-primary" id="hero-enter-btn" onclick="window.top.location.search='?view=studio'; return false;" style="text-decoration:none;display:inline-flex;align-items:center;">Enter Architectural Studio →</a>
                        <button class="btn-outline" id="hero-explore-btn">Explore System ↓</button>
                    </div>
                </div>

                <!-- LIVE TELEMETRY TICKER STRIP -->
                <div class="telemetry-strip">
                    <div class="ticker-track">
                        <span class="ticker-item">08 VEDIC ZONES</span>
                        <span class="ticker-sep">•</span>
                        <span class="ticker-item">NBC 2016 COMPLIANT</span>
                        <span class="ticker-sep">•</span>
                        <span class="ticker-item">3-WINDOW LIVE 3D</span>
                        <span class="ticker-sep">•</span>
                        <span class="ticker-item">₹ INSTANT BOQ</span>
                        <span class="ticker-sep">•</span>
                        <span class="ticker-item">AUTOCAD DXF + GLB</span>
                    </div>
                </div>
            </section>

            <!-- 4-STAGE SCROLL-REVEAL ARCHITECTURAL PIPELINE -->
            <section class="pipeline-section" id="system-section">
                <div class="section-head">
                    <div class="section-kicker">SPATIAL SYNTHESIS PIPELINE</div>
                    <h2 class="section-title">Four Pillars of Autonomous Residence Design</h2>
                </div>

                <div class="pipeline-grid">
                    <div class="stage-card tilt-card">
                        <div class="stage-num">01 / DETERMINISTIC GEOMETRY</div>
                        <h3 class="stage-heading">Zero-Overlap Shapely Spatial Packing</h3>
                        <p class="stage-desc">
                            Automated polygonal partitioning packs rooms strictly inside statutory Indian NBC 2016 front, rear, and side setbacks while aligning structural column grids and vertical staircase shafts across G, G+1, and G+2 storeys.
                        </p>
                        <div class="stage-tags">
                            <span class="stage-tag">SHAPELY VALIDATED</span>
                            <span class="stage-tag">NBC 2016 SETBACKS</span>
                            <span class="stage-tag">&lt;15% CORRIDOR WASTE</span>
                        </div>
                    </div>

                    <div class="stage-card tilt-card">
                        <div class="stage-num">02 / VEDIC VASTU INTELLIGENCE</div>
                        <h3 class="stage-heading">8-Direction Mandala & Conflict Optimizer</h3>
                        <p class="stage-desc">
                            Maps every room centroid to the 8-zone Vastu Purusha Mandala (<em>Ishanya</em>, <em>Agni</em>, <em>Nairutya</em>, <em>Vayavya</em>), protects the central <em>Brahmasthan</em>, and offers One-Click Optimization with remedial explanations.
                        </p>
                        <div class="stage-tags">
                            <span class="stage-tag">8-ZONE COMPASS</span>
                            <span class="stage-tag">BRAHMASTHAN GUARD</span>
                            <span class="stage-tag">1-CLICK REMEDIATION</span>
                        </div>
                    </div>

                    <div class="stage-card tilt-card">
                        <div class="stage-num">03 / 3-WINDOW LIVE 3D & INTERIORS</div>
                        <h3 class="stage-heading">Synchronized Map, Floor Model & Room Diorama</h3>
                        <p class="stage-desc">
                            Click any room on the 2D CAD map to isolate its floor in 3D cutaway and inspect an individual furnished 3D room diorama styled across Neo-Vedic Teak, Modern Minimalist, Contemporary Indian, or Warm Japandi.
                        </p>
                        <div class="stage-tags">
                            <span class="stage-tag">FLOOR ISOLATION</span>
                            <span class="stage-tag">4 INTERIOR THEMES</span>
                            <span class="stage-tag">60 FPS THREE.JS</span>
                        </div>
                    </div>

                    <div class="stage-card tilt-card">
                        <div class="stage-num">04 / BUDGET-DRIVEN LUXURY & EXPORTS</div>
                        <h3 class="stage-heading">Smart ₹ Unlocking & Fabrication Dossiers</h3>
                        <p class="stage-desc">
                            Calibrate target budgets from ₹15L to ₹2.5Cr to auto-unlock Car Parking, North-East Swimming Pools, and Acoustic Home Theaters—complete with ₹ Material BOQ, layered AutoCAD DXF, PDF Dossiers, and Blender GLB.
                        </p>
                        <div class="stage-tags">
                            <span class="stage-tag">₹ INSTANT BOQ</span>
                            <span class="stage-tag">AUTOCAD DXF</span>
                            <span class="stage-tag">PDF + GLB</span>
                        </div>
                    </div>
                </div>
            </section>

            <!-- PHASE 3: LAUNCH MAIN WORKING AREA PORTAL -->
            <section class="portal-section" id="specialist-team-section">
                <div style="margin-bottom: 28px;">
                    <div class="section-kicker">4-SPECIALIST MASTER TEAM</div>
                    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
                        <h2 class="section-title" style="margin-bottom:0;">Autonomous Multi-Disciplinary Sign-Off</h2>
                        <button type="button" id="cycle-spec-btn" class="btn-outline" style="padding:7px 14px;font-size:0.76rem;">Cycle 3D Focus →</button>
                    </div>
                    <div class="specialist-carousel" id="specialist-carousel">
                        <div class="spec-card active-focus">
                            <div style="font-size:1.3rem;">🏛️</div>
                            <div style="font-family:'Syne',sans-serif;font-weight:800;color:#1E1B18;margin:6px 0 4px 0;">Chief Architect</div>
                            <div style="font-size:0.82rem;color:#4A4339;line-height:1.45;">Enforces 3.5–4.5 ft walking corridors, natural cross-ventilation &amp; habitable aspect ratios.</div>
                        </div>
                        <div class="spec-card">
                            <div style="font-size:1.3rem;">🏗️</div>
                            <div style="font-family:'Syne',sans-serif;font-weight:800;color:#1E1B18;margin:6px 0 4px 0;">Structural Engineer</div>
                            <div style="font-size:0.82rem;color:#4A4339;line-height:1.45;">Validates ≥7.5'×11' stacked staircase cores, wet-shaft alignment &amp; ≤16 ft RCC spans.</div>
                        </div>
                        <div class="spec-card">
                            <div style="font-size:1.3rem;">🧱</div>
                            <div style="font-family:'Syne',sans-serif;font-weight:800;color:#1E1B18;margin:6px 0 4px 0;">Master Builder</div>
                            <div style="font-size:0.82rem;color:#4A4339;line-height:1.45;">Verifies 9″ outer / 4.5″ inner brick walls, door swing clearances &amp; ₹ Lakh BOQ fit.</div>
                        </div>
                        <div class="spec-card">
                            <div style="font-size:1.3rem;">🛋️</div>
                            <div style="font-family:'Syne',sans-serif;font-weight:800;color:#1E1B18;margin:6px 0 4px 0;">Interior Designer</div>
                            <div style="font-size:0.82rem;color:#4A4339;line-height:1.45;">Audits full-scale furniture clearances: ≥9.5' bedrooms, ≥12' living &amp; ≥5'×7' baths.</div>
                        </div>
                    </div>
                </div>
                <div class="portal-box">
                    <div class="portal-header">
                        <div>
                            <div class="section-kicker">READY TO DESIGN</div>
                            <h2 class="section-title">Enter the Architectural Studio</h2>
                        </div>
                        <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; color: var(--slate);">
                            Choose a residence template or launch with custom sliders
                        </div>
                    </div>

                    <div class="preset-grid">
                        <div class="preset-card" data-preset="starter">
                            <div>
                                <div class="preset-tier">Starter Residence</div>
                                <div class="preset-name">Starter 2BHK • ₹25L</div>
                            </div>
                            <div class="preset-specs">25×45 ft • East • 1 Floor • Modern Minimalist</div>
                            <div class="preset-action">Load Starter 2BHK →</div>
                        </div>

                        <div class="preset-card" data-preset="duplex">
                            <div>
                                <div class="preset-tier">Vedic Family Home</div>
                                <div class="preset-name">Vastu 3BHK Duplex • ₹55L</div>
                            </div>
                            <div class="preset-specs">30×50 ft • North • 2 Floors • Neo-Vedic Teak</div>
                            <div class="preset-action">Load 3BHK Duplex →</div>
                        </div>

                        <div class="preset-card" data-preset="luxury">
                            <div>
                                <div class="preset-tier">Flagship Estate (G+2)</div>
                                <div class="preset-name">Luxury 4BHK Villa • ₹1.1Cr</div>
                            </div>
                            <div class="preset-specs">40×60 ft • North • 3 Floors • Pool & Cinema</div>
                            <div class="preset-action">Load Luxury Villa →</div>
                        </div>
                    </div>

                    <div class="portal-launch-row">
                        <a href="?view=studio" target="_top" class="btn-launch-xl" id="portal-launch-btn" onclick="window.top.location.search='?view=studio'; return false;" style="text-decoration:none;display:inline-flex;align-items:center;">Launch Main Working Area →</a>
                    </div>
                </div>
            </section>
        </div>
    </main>

    <script>
        // =========================================================
        // 1. PHASE 1 CURTAIN PRELOADER ANIMATION + SKIP CONTROL
        // =========================================================
        const curtain = document.getElementById('preloader-curtain');
        const pctEl = document.getElementById('curtain-pct');
        const barEl = document.getElementById('curtain-bar');
        const skipBtn = document.getElementById('skip-intro-btn');

        let introDone = false;
        function liftCurtain() {
            if (introDone) return;
            introDone = true;
            pctEl.textContent = '100%';
            barEl.style.width = '100%';
            curtain.classList.add('lifted');
        }

        skipBtn.addEventListener('click', liftCurtain);

        const startTime = performance.now();
        const duration = 2150;
        function tickPreloader(now) {
            if (introDone) return;
            const p = Math.min(1, (now - startTime) / duration);
            const eased = 1 - Math.pow(1 - p, 2.5);
            const val = Math.floor(eased * 100);
            pctEl.textContent = String(val).padStart(3, '0') + '%';
            barEl.style.width = val + '%';
            if (p < 1) {
                requestAnimationFrame(tickPreloader);
            } else {
                setTimeout(liftCurtain, 180);
            }
        }
        requestAnimationFrame(tickPreloader);

        // =========================================================
        // 2. PHASE 2 INTERACTIVE 3D WEBGL ARCHITECTURAL PAVILION
        // =========================================================
        const canvas = document.getElementById('hero-webgl');
        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 200);
        camera.position.set(8.5, 5.2, 10.5);

        const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

        scene.add(new THREE.AmbientLight(0xF4F2ED, 0.65));
        const keyLight = new THREE.DirectionalLight(0xE5A93C, 1.3);
        keyLight.position.set(10, 14, 8);
        scene.add(keyLight);
        const rimLight = new THREE.DirectionalLight(0xD96B27, 0.9);
        rimLight.position.set(-10, 6, -8);
        scene.add(rimLight);

        const pavilion = new THREE.Group();
        pavilion.position.set(2.4, -0.4, 0);
        scene.add(pavilion);

        // Solid Architectural Volumes (fade/morph opacity smoothly on scroll)
        const solidMat = new THREE.MeshStandardMaterial({
            color: 0x1A1E26,
            roughness: 0.45,
            metalness: 0.25,
            transparent: true,
            opacity: 0.25
        });
        const wireMatBrass = new THREE.LineBasicMaterial({ color: 0xE5A93C, transparent: true, opacity: 0.65 });
        const wireMatTerra = new THREE.LineBasicMaterial({ color: 0xD96B27, transparent: true, opacity: 0.72 });
        const wireMatVellum = new THREE.LineBasicMaterial({ color: 0xF4F2ED, transparent: true, opacity: 0.25 });

        function addArchitecturalBox(w, h, d, x, y, z, edgeMat) {
            const geo = new THREE.BoxGeometry(w, h, d);
            const mesh = new THREE.Mesh(geo, solidMat);
            mesh.position.set(x, y, z);
            pavilion.add(mesh);

            const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geo), edgeMat);
            edges.position.set(x, y, z);
            pavilion.add(edges);
        }

        // Stepped Plinth, Core Columns, Cantilevered Slabs & Sacred Roof Canopy
        addArchitecturalBox(6.8, 0.28, 6.8, 0, -1.2, 0, wireMatVellum);
        addArchitecturalBox(5.6, 0.22, 5.6, 0, -0.92, 0, wireMatBrass);
        // 4 Corner Columns
        [[-2.2, -2.2], [2.2, -2.2], [-2.2, 2.2], [2.2, 2.2]].forEach(([cx, cz]) => {
            addArchitecturalBox(0.24, 3.0, 0.24, cx, 0.68, cz, wireMatVellum);
        });
        // Floor 1 & Floor 2 Cantilevered Plates
        addArchitecturalBox(4.8, 0.16, 4.4, 0.2, 0.55, 0, wireMatTerra);
        addArchitecturalBox(5.8, 0.18, 4.8, -0.2, 1.85, 0.2, wireMatBrass);
        addArchitecturalBox(4.0, 0.14, 3.6, 0.0, 2.95, -0.1, wireMatVellum);

        // Ground Mandala Grid Ring
        const ringGeo = new THREE.RingGeometry(4.4, 4.46, 64);
        const ringMat = new THREE.MeshBasicMaterial({ color: 0xE5A93C, side: THREE.DoubleSide, transparent: true, opacity: 0.45 });
        const ring = new THREE.Mesh(ringGeo, ringMat);
        ring.rotation.x = Math.PI / 2;
        ring.position.y = -1.32;
        pavilion.add(ring);

        let cursorX = 0, cursorY = 0;
        window.addEventListener('mousemove', (e) => {
            cursorX = (e.clientX / window.innerWidth - 0.5) * 2;
            cursorY = (e.clientY / window.innerHeight - 0.5) * 2;
        });

        let scrollNorm = 0;
        window.addEventListener('scroll', () => {
            const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
            scrollNorm = window.scrollY / maxScroll;
            solidMat.opacity = 0.22 + scrollNorm * 0.62;
        });

        window.addEventListener('resize', () => {
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        });

        function animateHero(t) {
            requestAnimationFrame(animateHero);
            const targetRotY = t * 0.00022 + cursorX * 0.28 + scrollNorm * 1.4;
            const targetRotX = cursorY * 0.10 + scrollNorm * 0.15;
            pavilion.rotation.y += (targetRotY - pavilion.rotation.y) * 0.06;
            pavilion.rotation.x += (targetRotX - pavilion.rotation.x) * 0.06;
            camera.lookAt(0.8, 0.5, 0);
            renderer.render(scene, camera);
        }
        requestAnimationFrame(animateHero);

        // =========================================================
        // 3. INTERSECTION OBSERVER & 3D TILT CARDS
        // =========================================================
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('in-view');
                }
            });
        }, { threshold: 0.15 });

        document.querySelectorAll('.stage-card').forEach(card => observer.observe(card));

        document.querySelectorAll('.tilt-card').forEach(card => {
            card.addEventListener('mousemove', (e) => {
                const r = card.getBoundingClientRect();
                const x = (e.clientX - r.left) / r.width - 0.5;
                const y = (e.clientY - r.top) / r.height - 0.5;
                card.style.transform = `perspective(900px) rotateX(${(-y * 5).toFixed(2)}deg) rotateY(${(x * 5).toFixed(2)}deg) translateY(-2px)`;
            });
            card.addEventListener('mouseleave', () => {
                card.style.transform = '';
            });
        });

        // =========================================================
        // 4. STREAMLIT STUDIO HANDOFF BRIDGE
        // =========================================================
        function launchStudio(presetKey) {
            const qs = presetKey ? `?view=studio&preset=${presetKey}` : `?view=studio`;
            try {
                window.top.location.search = qs;
            } catch (err) {
                try {
                    window.parent.location.search = qs;
                } catch (err2) {
                    window.location.href = qs;
                }
            }
        }

        function scrollToSection(sectionId) {
            const target = document.getElementById(sectionId);
            if (!target) return;
            const top = target.getBoundingClientRect().top + window.scrollY;
            try {
                (window.parent || window).scrollTo({ top, behavior: 'smooth' });
            } catch (e) {
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        }

        const syncHeight = () => {
            if (window.frameElement) {
                window.frameElement.style.height = document.documentElement.scrollHeight + 'px';
            }
        };
        window.addEventListener('load', syncHeight);
        window.addEventListener('resize', syncHeight);
        if (window.ResizeObserver) {
            new ResizeObserver(syncHeight).observe(document.body);
        }

        document.getElementById('hero-enter-btn').addEventListener('click', (e) => {
            e.preventDefault();
            launchStudio('');
        });
        document.getElementById('hero-explore-btn').addEventListener('click', () => {
            scrollToSection('system-section');
        });
        document.getElementById('portal-launch-btn').addEventListener('click', (e) => {
            e.preventDefault();
            launchStudio('');
        });
        document.querySelectorAll('.preset-card').forEach(card => {
            card.addEventListener('click', () => {
                launchStudio(card.getAttribute('data-preset'));
            });
        });

        // Precision CAD Crosshair + Golden-Hour Spotlight
        const crosshair = document.getElementById('cad-crosshair');
        const spotlight = document.getElementById('hero-spotlight');
        window.addEventListener('mousemove', (e) => {
            if (crosshair) {
                crosshair.style.left = e.clientX + 'px';
                crosshair.style.top = e.clientY + 'px';
            }
            if (spotlight) {
                spotlight.style.background = `radial-gradient(520px circle at ${e.clientX}px ${e.clientY}px, rgba(181, 130, 37, 0.16), transparent 70%)`;
            }
        });

        // 4-Specialist Perspective Carousel Cycle
        let specIdx = 0;
        const specCards = Array.from(document.querySelectorAll('#specialist-carousel .spec-card'));
        const cycleBtn = document.getElementById('cycle-spec-btn');
        if (cycleBtn && specCards.length) {
            cycleBtn.addEventListener('click', () => {
                specCards[specIdx].classList.remove('active-focus');
                specIdx = (specIdx + 1) % specCards.length;
                specCards[specIdx].classList.add('active-focus');
            });
        }

        // Web Audio API Ambient Atelier Pad (muted until clicked)
        let audioCtx = null;
        let audioGain = null;
        let audioPlaying = false;
        const audioBtn = document.getElementById('atelier-audio-btn');
        if (audioBtn) {
            audioBtn.addEventListener('click', () => {
                if (!audioPlaying) {
                    const Ctx = window.AudioContext || window.webkitAudioContext;
                    if (!Ctx) return;
                    if (!audioCtx) {
                        audioCtx = new Ctx();
                        audioGain = audioCtx.createGain();
                        audioGain.gain.value = 0.035;
                        audioGain.connect(audioCtx.destination);
                        [196.0, 293.66, 392.0].forEach(freq => {
                            const osc = audioCtx.createOscillator();
                            osc.type = 'sine';
                            osc.frequency.value = freq;
                            osc.connect(audioGain);
                            osc.start();
                        });
                    } else if (audioCtx.state === 'suspended') {
                        audioCtx.resume();
                    }
                    audioGain.gain.value = 0.035;
                    audioPlaying = true;
                    audioBtn.textContent = '🔊 Atelier Sound';
                } else {
                    if (audioGain) audioGain.gain.value = 0.0;
                    audioPlaying = false;
                    audioBtn.textContent = '🔇 Sound Off';
                }
            });
        }
    </script>
</body>
</html>
"""
    components.html(html_content, height=height, scrolling=False)
