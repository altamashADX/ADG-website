"use client";

import {
  useEffect,
  useRef,
  useState,
  type MouseEvent,
  type ReactNode,
} from "react";

/**
 * Top hairline architectural scroll progress indicator.
 */
export function ScrollProgressRail() {
  const barRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    let raf = 0;

    const update = () => {
      raf = 0;
      const el = barRef.current;
      if (!el) return;
      const doc = document.documentElement;
      const max = doc.scrollHeight - window.innerHeight;
      const pct = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      el.style.transform = `scaleX(${pct})`;
    };

    const onScroll = () => {
      if (!raf) {
        raf = window.requestAnimationFrame(update);
      }
    };

    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    return () => {
      if (raf) window.cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-x-0 top-0 z-50 h-[2px] bg-transparent"
    >
      <div
        ref={barRef}
        className="h-full w-full origin-left bg-[#D4AF37]"
        style={{ transform: "scaleX(0)" }}
      />
    </div>
  );
}

/**
 * Scroll-driven 3D perspective stage that rotates, translates in Z/Y,
 * and subtly scales elements smoothly as they travel through the viewport.
 */
export function ScrollStage3D({
  children,
  className = "",
  maxRotateX = 8,
  maxTranslateY = 24,
}: {
  children: ReactNode;
  className?: string;
  maxRotateX?: number;
  maxTranslateY?: number;
}) {
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let raf = 0;
    const update = () => {
      raf = 0;
      const el = ref.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const vh = window.innerHeight || 900;
      // Normalized position: -1 (below viewport) .. 0 (center) .. +1 (above)
      const center = rect.top + rect.height * 0.5;
      const progress = Math.max(-1, Math.min(1, (vh * 0.52 - center) / vh));
      const rotX = (-progress * maxRotateX).toFixed(2);
      const transY = (-progress * maxTranslateY).toFixed(2);
      const scale = (1 - Math.abs(progress) * 0.025).toFixed(4);
      el.style.transform = `perspective(1400px) rotateX(${rotX}deg) translate3d(0, ${transY}px, 0) scale(${scale})`;
    };

    const onScroll = () => {
      if (!raf) raf = window.requestAnimationFrame(update);
    };

    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    return () => {
      if (raf) window.cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [maxRotateX, maxTranslateY]);

  return (
    <div
      ref={ref}
      className={`will-change-transform ${className}`}
      style={{ transformStyle: "preserve-3d" }}
    >
      {children}
    </div>
  );
}

/**
 * Sticky 3D stacking card deck inspired by architectural layered folders.
 * As the user scrolls past each card, it recedes gently in 3D space while the next card overlaps it.
 */
export function StickyDeckCard3D({
  children,
  index,
  className = "",
}: {
  children: ReactNode;
  index: number;
  className?: string;
}) {
  const outerRef = useRef<HTMLDivElement | null>(null);
  const cardRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let raf = 0;
    const update = () => {
      raf = 0;
      const outer = outerRef.current;
      const card = cardRef.current;
      if (!outer || !card) return;
      const rect = outer.getBoundingClientRect();
      const stickyTop = 84 + index * 18;
      // Only compress/tilt once card reaches its sticky lock point
      const past = Math.max(0, Math.min(1, (stickyTop - rect.top) / 480));
      const scale = (1 - past * 0.045).toFixed(4);
      const rotX = (past * 4.5).toFixed(2);
      card.style.transform = `perspective(1500px) rotateX(${rotX}deg) scale(${scale})`;
    };

    const onScroll = () => {
      if (!raf) raf = window.requestAnimationFrame(update);
    };

    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    return () => {
      if (raf) window.cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [index]);

  return (
    <div
      ref={outerRef}
      style={{ top: `${84 + index * 18}px`, zIndex: 10 + index }}
      className="lg:sticky"
    >
      <div
        ref={cardRef}
        className={`origin-top transition-shadow duration-300 will-change-transform ${className}`}
        style={{ transformStyle: "preserve-3d" }}
      >
        {children}
      </div>
    </div>
  );
}

/**
 * Interactive 3D pointer tilt container with subtle architectural gold highlight.
 */
export function InteractiveTilt3D({
  children,
  className = "",
  maxTiltDeg = 6,
}: {
  children: ReactNode;
  className?: string;
  maxTiltDeg?: number;
}) {
  const [transform, setTransform] = useState(
    "perspective(1200px) rotateX(0deg) rotateY(0deg) scale3d(1,1,1)",
  );
  const [glare, setGlare] = useState({ x: 50, y: 50, opacity: 0 });
  const canTiltRef = useRef(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const finePointer = window.matchMedia("(pointer: fine)").matches;
    const reduced = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    canTiltRef.current = finePointer && !reduced;
  }, []);

  const onMove = (e: MouseEvent<HTMLDivElement>) => {
    if (!canTiltRef.current) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const nx = (e.clientX - rect.left) / rect.width;
    const ny = (e.clientY - rect.top) / rect.height;
    const rotY = ((nx - 0.5) * 2 * maxTiltDeg).toFixed(2);
    const rotX = ((0.5 - ny) * 2 * maxTiltDeg).toFixed(2);
    setTransform(
      `perspective(1200px) rotateX(${rotX}deg) rotateY(${rotY}deg) scale3d(1.015,1.015,1.015)`,
    );
    setGlare({ x: nx * 100, y: ny * 100, opacity: 0.14 });
  };

  const onLeave = () => {
    if (!canTiltRef.current) return;
    setTransform(
      "perspective(1200px) rotateX(0deg) rotateY(0deg) scale3d(1,1,1)",
    );
    setGlare((prev) => ({ ...prev, opacity: 0 }));
  };

  return (
    <div
      onMouseMove={onMove}
      onMouseLeave={onLeave}
      style={{ transform, transformStyle: "preserve-3d" }}
      className={`relative transition-transform duration-300 ease-out will-change-transform ${className}`}
    >
      {children}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 transition-opacity duration-300"
        style={{
          opacity: glare.opacity,
          background: `radial-gradient(circle at ${glare.x}% ${glare.y}%, rgba(212,175,55,0.45), transparent 60%)`,
        }}
      />
    </div>
  );
}
