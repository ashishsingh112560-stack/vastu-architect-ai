"use client";

import React, { useEffect, useState } from "react";

interface IntroCurtainProps {
  onComplete?: () => void;
}

export default function IntroCurtain({ onComplete }: IntroCurtainProps) {
  const [pct, setPct] = useState(0);
  const [lifted, setLifted] = useState(false);
  const [gone, setGone] = useState(false);

  useEffect(() => {
    let rafId = 0;
    const start = performance.now();
    const duration = 2000;

    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      setPct(Math.round(eased * 100));
      if (progress < 1) {
        rafId = requestAnimationFrame(tick);
      } else {
        setTimeout(() => {
          setLifted(true);
          onComplete?.();
          setTimeout(() => setGone(true), 850);
        }, 180);
      }
    };
    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [onComplete]);

  if (gone) return null;

  return (
    <div
      id="intro-curtain"
      style={{
        position: "fixed",
        inset: 0,
        zIndex: 9999,
        backgroundColor: "#EAE0C8",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        transform: lifted ? "translateY(-100%)" : "translateY(0)",
        transition: "transform 0.85s cubic-bezier(0.76, 0, 0.24, 1)",
        pointerEvents: lifted ? "none" : "auto",
      }}
    >
      <button
        type="button"
        onClick={() => {
          setLifted(true);
          onComplete?.();
          setTimeout(() => setGone(true), 700);
        }}
        className="font-mono-tech"
        style={{
          position: "absolute",
          top: 28,
          right: 32,
          padding: "8px 16px",
          borderRadius: 999,
          border: "1px solid rgba(30,27,24,0.22)",
          background: "#F6F1E3",
          color: "#1E1B18",
          fontSize: 12,
          fontWeight: 700,
          cursor: "pointer",
        }}
      >
        Skip Intro ↵
      </button>

      <div style={{ textAlign: "center" }}>
        <svg viewBox="0 0 200 200" width="170" height="170" style={{ margin: "0 auto 18px" }}>
          <rect
            x="20"
            y="20"
            width="160"
            height="160"
            fill="none"
            stroke="#B84A27"
            strokeWidth="1.8"
            strokeDasharray="640"
            strokeDashoffset={640 - (640 * pct) / 100}
          />
          <polygon
            points="100,20 180,100 100,180 20,100"
            fill="none"
            stroke="#B58225"
            strokeWidth="1.5"
            strokeDasharray="460"
            strokeDashoffset={460 - (460 * pct) / 100}
          />
          <circle
            cx="100"
            cy="100"
            r="52"
            fill="none"
            stroke="#1E1B18"
            strokeWidth="1.2"
            strokeDasharray="340"
            strokeDashoffset={340 - (340 * pct) / 100}
          />
          <circle cx="100" cy="100" r="18" fill="none" stroke="#B84A27" strokeWidth="1.4" />
        </svg>

        <div className="font-syne" style={{ fontSize: "1.35rem", fontWeight: 800, color: "#1E1B18", letterSpacing: "0.08em" }}>
          VASTU ARCHITECT AI
        </div>
        <div className="font-mono-tech" style={{ fontSize: "0.78rem", color: "#665E52", marginTop: 6 }}>
          DRAFTING SACRED GEOMETRY • {String(pct).padStart(3, "0")}%
        </div>
      </div>
    </div>
  );
}
