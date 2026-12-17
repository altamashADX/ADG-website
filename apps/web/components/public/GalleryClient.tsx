"use client";

import Image from "next/image";
import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Maximize2, X } from "lucide-react";
import type { AdgPhotoAsset } from "@/lib/adg-media";

const CATEGORIES = [
  "All",
  "Signage & Fascia",
  "Interiors & Features",
  "Workshop & Fabrication",
] as const;

export function GalleryClient({
  photos,
}: {
  photos: readonly AdgPhotoAsset[];
}) {
  const [activeCat, setActiveCat] = useState<string>("All");
  const [lightboxIdx, setLightboxIdx] = useState<number | null>(null);

  const visible =
    activeCat === "All"
      ? photos
      : photos.filter((p) => p.category === activeCat);

  const activePhoto =
    lightboxIdx !== null && visible[lightboxIdx] ? visible[lightboxIdx] : null;

  useEffect(() => {
    if (lightboxIdx === null) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setLightboxIdx(null);
      if (e.key === "ArrowRight") {
        setLightboxIdx((i) =>
          i === null ? null : (i + 1) % visible.length,
        );
      }
      if (e.key === "ArrowLeft") {
        setLightboxIdx((i) =>
          i === null ? null : (i - 1 + visible.length) % visible.length,
        );
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [lightboxIdx, visible.length]);

  return (
    <div>
      {/* Filter Tabs */}
      <div
        className="flex flex-wrap gap-2 border-b border-white/15 pb-6"
        role="tablist"
        aria-label="Filter gallery by work type"
      >
        {CATEGORIES.map((cat) => {
          const selected = activeCat === cat;
          const count =
            cat === "All"
              ? photos.length
              : photos.filter((p) => p.category === cat).length;
          return (
            <button
              key={cat}
              type="button"
              role="tab"
              aria-selected={selected}
              onClick={() => {
                setActiveCat(cat);
                setLightboxIdx(null);
              }}
              className={`border px-4 py-2 pub-mono text-[11px] uppercase tracking-[0.16em] transition-colors ${
                selected
                  ? "border-[#D4AF37] bg-[#D4AF37] text-[#090909]"
                  : "border-white/20 bg-[#090909] text-[#EFEEE9] hover:border-[#D4AF37]"
              }`}
            >
              {cat} ({count})
            </button>
          );
        })}
      </div>

      {/* Photo Grid */}
      <div className="mt-10 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {visible.map((photo, idx) => (
          <figure
            key={photo.id}
            className="group overflow-hidden border border-white/15 bg-[#090909] transition-colors hover:border-[#D4AF37]/60"
          >
            <button
              type="button"
              onClick={() => setLightboxIdx(idx)}
              aria-label={`Inspect ${photo.title}`}
              className="relative block aspect-[4/3] w-full overflow-hidden bg-[#10100F] text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#D4AF37]"
            >
              <Image
                src={photo.src}
                alt={photo.alt}
                width={photo.width}
                height={photo.height}
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 33vw"
                className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
              />
              <span className="absolute right-3 top-3 inline-flex h-8 w-8 items-center justify-center border border-white/20 bg-[#090909]/80 text-[#EFEEE9] opacity-85 transition-opacity group-hover:border-[#D4AF37] group-hover:text-[#D4AF37]">
                <Maximize2 className="h-3.5 w-3.5" aria-hidden="true" />
              </span>
            </button>

            <figcaption className="border-t border-white/10 p-4">
              <div className="flex items-center justify-between gap-2 pub-mono text-[10px] uppercase tracking-[0.14em] text-[#D4AF37]">
                <span>{photo.category}</span>
                <span className="text-[#A7A59E]">{photo.locationNote}</span>
              </div>
              <p className="mt-1.5 pub-display text-base font-bold text-[#EFEEE9]">
                {photo.title}
              </p>
            </figcaption>
          </figure>
        ))}
      </div>

      {/* Lightbox Dialog */}
      {activePhoto && lightboxIdx !== null && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 p-4 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-label={activePhoto.title}
          onClick={() => setLightboxIdx(null)}
        >
          <div
            className="relative w-full max-w-5xl border border-white/20 bg-[#090909] p-4 sm:p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-4 flex items-center justify-between gap-4 border-b border-white/10 pb-3">
              <div>
                <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                  {activePhoto.category} · {lightboxIdx + 1} / {visible.length}
                </p>
                <p className="mt-0.5 pub-display text-lg font-bold text-[#EFEEE9]">
                  {activePhoto.title}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setLightboxIdx(null)}
                aria-label="Close image preview"
                className="inline-flex h-9 w-9 items-center justify-center border border-white/20 text-[#EFEEE9] hover:border-[#D4AF37]"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>

            <div className="relative flex max-h-[70vh] items-center justify-center overflow-hidden bg-[#10100F]">
              <Image
                src={activePhoto.src}
                alt={activePhoto.alt}
                width={activePhoto.width}
                height={activePhoto.height}
                className="max-h-[70vh] w-auto object-contain"
              />
            </div>

            <div className="mt-4 flex items-center justify-between gap-4">
              <button
                type="button"
                onClick={() =>
                  setLightboxIdx(
                    (lightboxIdx - 1 + visible.length) % visible.length,
                  )
                }
                className="inline-flex items-center gap-1.5 border border-white/20 px-4 py-2 pub-mono text-xs uppercase tracking-[0.15em] text-[#EFEEE9] hover:border-[#D4AF37]"
              >
                <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                <span>Previous</span>
              </button>

              <p className="hidden text-center text-xs text-[#A7A59E] sm:block">
                {activePhoto.alt}
              </p>

              <button
                type="button"
                onClick={() =>
                  setLightboxIdx((lightboxIdx + 1) % visible.length)
                }
                className="inline-flex items-center gap-1.5 border border-white/20 px-4 py-2 pub-mono text-xs uppercase tracking-[0.15em] text-[#EFEEE9] hover:border-[#D4AF37]"
              >
                <span>Next</span>
                <ChevronRight className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
