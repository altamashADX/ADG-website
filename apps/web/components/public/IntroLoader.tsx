"use client";

import { useEffect, useState } from "react";
import { AdgLogo } from "@/components/public/AdgLogo";

const INTRO_SESSION_KEY = "adg_studio_intro_v1";

/**
 * Architectural studio intro curtain that plays once per browser session,
 * honours `prefers-reduced-motion`, and never blocks initial DOM content or SEO crawlers.
 */
export function IntroLoader() {
  const [phase, setPhase] = useState<"idle" | "active" | "lifting" | "done">(
    "idle",
  );
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    if (typeof window === "undefined") return;

    const reduced = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    if (reduced) {
      return;
    }

    try {
      if (window.sessionStorage.getItem(INTRO_SESSION_KEY) === "1") {
        return;
      }
      window.sessionStorage.setItem(INTRO_SESSION_KEY, "1");
    } catch {
      // Proceed even if sessionStorage is restricted
    }

    const startFrame = window.requestAnimationFrame(() => {
      setPhase("active");
    });

    const start = performance.now();
    const duration = 760;
    let rafId = 0;

    const tick = (now: number) => {
      const ratio = Math.min(1, (now - start) / duration);
      // Ease out cubic
      const eased = 1 - Math.pow(1 - ratio, 3);
      setProgress(Math.round(eased * 100));
      if (ratio < 1) {
        rafId = window.requestAnimationFrame(tick);
      } else {
        setPhase("lifting");
      }
    };

    rafId = window.requestAnimationFrame(tick);

    const doneTimer = window.setTimeout(() => {
      setPhase("done");
    }, 1250);

    return () => {
      window.cancelAnimationFrame(startFrame);
      window.cancelAnimationFrame(rafId);
      window.clearTimeout(doneTimer);
    };
  }, []);

  if (phase === "idle" || phase === "done") {
    return null;
  }

  return (
    <div
      aria-hidden="true"
      className={`fixed inset-0 z-[100] flex flex-col justify-between bg-[#090909] px-6 py-8 text-[#EFEEE9] transition-transform duration-500 ease-[cubic-bezier(0.76,0,0.24,1)] sm:px-10 ${
        phase === "lifting"
          ? "pointer-events-none -translate-y-full"
          : "translate-y-0"
      }`}
    >
      <div className="flex items-center justify-between border-b border-white/15 pb-4 pub-mono text-[10px] uppercase tracking-[0.22em] text-[#A7A59E]">
        <span>AD GRAPHICS &amp; COMPANY</span>
        <span className="text-[#D4AF37]">KOLKATA · STUDIO &amp; WORKSHOP</span>
      </div>

      <div className="mx-auto flex max-w-md flex-col items-center text-center">
        <div
          className="transition-transform duration-700"
          style={{
            transform: `perspective(900px) rotateX(${(1 - progress / 100) * 18}deg) scale(${0.92 + (progress / 100) * 0.08})`,
          }}
        >
          <AdgLogo className="h-20 w-auto sm:h-24" priority alt="" />
        </div>

        <p className="mt-6 pub-display text-lg font-bold tracking-[0.12em] text-[#EFEEE9] sm:text-xl">
          DESIGN · SIGNAGE · FABRICATION · INTERIORS
        </p>

        <div className="mt-6 h-[2px] w-64 overflow-hidden bg-white/15">
          <div
            className="h-full bg-[#D4AF37] transition-[width] duration-75"
            style={{ width: `${progress}%` }}
          />
        </div>

        <p className="mt-3 pub-mono text-xs tabular-nums tracking-[0.22em] text-[#D4AF37]">
          {String(progress).padStart(3, "0")}%
        </p>
      </div>

      <div className="flex items-center justify-between border-t border-white/15 pt-4 pub-mono text-[10px] uppercase tracking-[0.18em] text-[#A7A59E]">
        <span>47B MUZAFFAR AHMED ST.</span>
        <span>8A RIPON ST.</span>
      </div>
    </div>
  );
}
